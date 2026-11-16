"""Canal de tiempo real (WebSocket) y emisión de tickets de conexión.

Endpoints:

- ``POST /api/realtime/ticket`` — HTTP normal, autenticado con Bearer. Valida
  los recursos pedidos y devuelve un JWT de vida corta con los canales ya
  autorizados.
- ``WS /api/realtime/ws?ticket=...`` — handshake del socket. nginx necesita un
  ``location`` propio para este prefijo (ver ``docs/TIEMPO_REAL.md``); el bloque
  genérico ``/api/`` manda ``Connection: ""`` y rompe el upgrade.
- ``GET /api/realtime/estado`` — diagnóstico (solo especialistas DRE): pid del
  worker, conexiones y canales. Sirve para comprobar el fan-out entre workers.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_active_user, get_current_superuser, oauth2_scheme
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, get_db
from app.realtime.auth import crear_ticket, leer_ticket, origen_permitido, sesion_vigente
from app.realtime.bus import bus
from app.realtime.canales import canales_autorizados
from app.realtime.hub import Conexion, hub

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter()

SUBPROTOCOLO = "sieva.v1"
MAX_MENSAJE = 4096  # bytes; el cliente solo manda ping/subscribe/unsubscribe


class TicketRequest(BaseModel):
    # Recursos que el cliente quiere escuchar. El servidor decide si puede.
    asignacion_ids: list[int] = Field(default_factory=list)


@router.post("/ticket")
async def crear_ticket_ws(
    payload: TicketRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
    token: str = Depends(oauth2_scheme),
):
    if not settings.realtime_enabled:
        raise HTTPException(503, "El canal de tiempo real está deshabilitado")

    try:
        datos_token = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        raise HTTPException(401, "Token inválido")
    sesion_jti = datos_token.get("jti")
    if not sesion_jti:
        raise HTTPException(401, "Sesión sin identificador")

    canales = await canales_autorizados(
        db,
        usuario_id=current_user.id,
        rol_codigo=current_user.rol_codigo,
        institucion_educativa_id=current_user.institucion_educativa_id,
        asignacion_ids=payload.asignacion_ids,
        tiene_modulo_asignaciones=current_user.tiene_modulo("asignaciones"),
    )

    return {
        "ticket": crear_ticket(
            usuario_id=current_user.id,
            rol_codigo=current_user.rol_codigo,
            sesion_jti=sesion_jti,
            canales=canales,
        ),
        "canales": canales,
        "expires_in": settings.realtime_ticket_ttl_seconds,
        "poll_ms": settings.realtime_poll_ms,
    }


@router.get("/estado")
async def estado_realtime(current_user=Depends(get_current_superuser)):
    """Diagnóstico del proceso que atendió la request (uno de los 8 workers)."""
    return {
        "pid": os.getpid(),
        "conexiones": hub.total,
        "canales": hub.canales_activos(),
        "bus_ultimo_id": bus.ultimo_id,
        "realtime_enabled": settings.realtime_enabled,
        "poll_ms": settings.realtime_poll_ms,
    }


async def _vigilar_sesion(conn: Conexion) -> None:
    """Cierra el socket si la sesión de acceso se revoca (logout o admin)."""
    intervalo = max(15, settings.realtime_session_check_seconds)
    while True:
        await asyncio.sleep(intervalo)
        try:
            async with AsyncSessionLocal() as db:
                if not await sesion_vigente(db, conn.sesion_jti):
                    await hub.cerrar(conn, 4401, "Sesión cerrada")
                    return
        except asyncio.CancelledError:
            raise
        except Exception:
            # Un fallo de base de datos no debe echar a los usuarios conectados.
            logger.exception("Tiempo real: no se pudo revalidar la sesión")


def _procesar_mensaje(conn: Conexion, raw: str) -> None:
    """Comandos del cliente. Todo lo que responde se encola (un solo escritor)."""
    try:
        mensaje = json.loads(raw)
    except ValueError:
        return
    if not isinstance(mensaje, dict):
        return

    tipo = mensaje.get("t")

    if tipo == "ping":
        conn.enviar({"v": 1, "t": "pong", "now": datetime.now(timezone.utc).isoformat()})
        return

    if tipo == "subscribe":
        datos = leer_ticket(mensaje.get("ticket"))
        if datos is None:
            conn.enviar({"v": 1, "t": "error", "code": "ticket_invalido"})
            return
        nuevos = hub.agregar_canales(conn, datos["canales"])
        conn.enviar({"v": 1, "t": "subscribed", "canales": sorted(conn.canales), "nuevos": nuevos})
        return

    if tipo == "unsubscribe":
        canal = mensaje.get("canal")
        if isinstance(canal, str):
            hub.quitar_canal(conn, canal)
            conn.enviar({"v": 1, "t": "subscribed", "canales": sorted(conn.canales)})
        return


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """Handshake → registro en el hub → bucle de lectura."""
    ofrecidos = websocket.scope.get("subprotocols") or []
    await websocket.accept(subprotocol=SUBPROTOCOLO if SUBPROTOCOLO in ofrecidos else None)

    datos = leer_ticket(websocket.query_params.get("ticket"))
    if datos is None:
        await websocket.close(code=4401, reason="Ticket inválido")
        return

    if not origen_permitido(websocket.headers.get("origin")):
        await websocket.close(code=4403, reason="Origen no permitido")
        return

    try:
        async with AsyncSessionLocal() as db:
            vigente = await sesion_vigente(db, datos.get("sid"))
    except Exception:
        logger.exception("Tiempo real: error al validar la sesión")
        vigente = False

    if not vigente:
        await websocket.close(code=4401, reason="Sesión cerrada")
        return

    conn = Conexion(
        ws=websocket,
        canales=set(datos["canales"]),
        usuario_id=int(datos["sub"]),
        rol=datos.get("rol"),
        sesion_jti=datos["sid"],
    )

    escritor = asyncio.create_task(hub.bombear(conn), name=f"ws-escritor-{conn.usuario_id}")
    vigilante = asyncio.create_task(_vigilar_sesion(conn), name=f"ws-vigia-{conn.usuario_id}")

    # El hello se encola ANTES de registrar la conexión: así ningún evento del
    # bus puede llegar antes que él al cliente.
    conn.enviar({
        "v": 1,
        "t": "hello",
        "canales": sorted(conn.canales),
        "pid": os.getpid(),
        "now": datetime.now(timezone.utc).isoformat(),
        "servidor": settings.app_name,
    })
    hub.agregar(conn)
    logger.info(
        "Tiempo real: conexión de user=%s rol=%s canales=%s (pid=%s, total=%s)",
        conn.usuario_id, conn.rol, sorted(conn.canales), os.getpid(), hub.total,
    )

    try:
        while True:
            raw = await websocket.receive_text()
            if len(raw) > MAX_MENSAJE:
                await hub.cerrar(conn, 1009, "Mensaje demasiado grande")
                break
            _procesar_mensaje(conn, raw)
    except WebSocketDisconnect:
        pass
    except RuntimeError:
        # El socket ya estaba cerrado (cierre pedido por el hub).
        pass
    except Exception:
        logger.exception("Tiempo real: error en el bucle del socket")
    finally:
        for tarea in (escritor, vigilante):
            tarea.cancel()
        hub.quitar(conn)
        logger.info("Tiempo real: desconexión de user=%s (total=%s)", conn.usuario_id, hub.total)
