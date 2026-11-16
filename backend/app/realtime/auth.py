"""Autenticación del canal de tiempo real.

El navegador no puede enviar ``Authorization`` en ``new WebSocket(...)``, y
poner el JWT de 8 horas en la query string lo dejaría en los logs de nginx.
Por eso hay dos pasos:

1. ``POST /api/realtime/ticket`` (HTTP normal, con Bearer) valida la sesión y
   devuelve un JWT de vida corta que ya lleva dentro los canales autorizados.
2. El handshake usa ese ticket en ``?ticket=...``: si se filtra en un log, ya
   caducó; y no permite pedir canales distintos a los firmados.

El ticket conserva el ``jti`` de la sesión de acceso (``sid``) para poder
cerrar el socket cuando el usuario cierra sesión o un administrador la revoca.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt

from app.api.dependencies import _sesion_activa
from app.core.config import get_settings

log = logging.getLogger(__name__)

settings = get_settings()

SCOPE_WS = "ws"


def crear_ticket(
    *,
    usuario_id: int,
    rol_codigo: str,
    sesion_jti: str,
    canales: list[str],
) -> str:
    ahora = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "scope": SCOPE_WS,
        "sub": str(usuario_id),
        "rol": rol_codigo,
        "sid": sesion_jti,
        "canales": canales,
        "iat": ahora,
        "exp": ahora + timedelta(seconds=settings.realtime_ticket_ttl_seconds),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def leer_ticket(ticket: str | None) -> dict[str, Any] | None:
    if not ticket:
        return None
    try:
        datos = jwt.decode(ticket, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        return None
    if datos.get("scope") != SCOPE_WS:
        return None
    if not datos.get("sub") or not datos.get("sid"):
        return None
    if not isinstance(datos.get("canales"), list):
        return None
    return datos


def origen_permitido(origin: str | None) -> bool:
    """WebSocket no pasa por CORS: hay que validar el Origin a mano (CSWSH).

    Si el cliente no manda Origin (clientes no-navegador, herramientas de
    diagnóstico) se acepta: el ticket sigue siendo obligatorio y de vida corta.
    """
    if not origin:
        return True
    return origin.rstrip("/") in {o.rstrip("/") for o in settings.cors_origins}


async def sesion_vigente(db, sesion_jti: str | None) -> bool:
    """True si el jti corresponde a una sesión abierta y no revocada."""
    if not sesion_jti:
        return False
    return await _sesion_activa(db, sesion_jti)
