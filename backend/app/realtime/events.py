"""API pública para emitir eventos de tiempo real desde las rutas.

Uso típico dentro de una ruta que ya tiene una ``AsyncSession``:

    await publicar(
        db,
        canal=canal_asignacion(asignacion_id),
        tipo="intento.iniciado",
        data={"estudiante_id": estudiante_id, ...},
    )

La fila se inserta en la misma transacción que el cambio de negocio: si la
request falla y hace rollback, el evento no se emite. El commit lo hace
``get_db()`` al salir.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.evento_realtime import EventoRealtime

from .canales import canal_asignacion

log = logging.getLogger(__name__)

settings = get_settings()


async def publicar(
    db: AsyncSession,
    *,
    canal: str,
    tipo: str,
    data: dict[str, Any] | None = None,
) -> None:
    """Registra un evento en el outbox. Nunca lanza: el tiempo real es accesorio.

    El INSERT va dentro de un SAVEPOINT y se hace flush aquí mismo, por dos
    motivos:

    - Si la tabla no existe (migración pendiente) el fallo se queda en el
      savepoint. Sin esto el error aparecería en el commit de ``get_db()`` y
      tumbaría una operación de negocio ya realizada (por ejemplo, un examen
      recién calificado).
    - El flush es solo del evento (``flush([evento])``) para no arrastrar
      objetos pendientes de otras partes de la sesión y tragarnos sus errores.
    """
    if not settings.realtime_enabled:
        return
    try:
        payload = json.dumps(data or {}, ensure_ascii=False, default=str)
        evento = EventoRealtime(canal=canal, tipo=tipo, payload=payload)
        async with db.begin_nested():
            db.add(evento)
            await db.flush([evento])
    except Exception:
        # Un fallo aquí no debe tumbar la operación de negocio (guardar una
        # respuesta, calificar un examen).
        log.exception("Tiempo real: no se pudo registrar el evento %s", tipo)


async def publicar_asignacion(
    db: AsyncSession,
    *,
    asignacion_id: int,
    tipo: str,
    data: dict[str, Any] | None = None,
) -> None:
    """Atajo para el canal de una asignación (reporte en vivo)."""
    await publicar(db, canal=canal_asignacion(asignacion_id), tipo=tipo, data=data)
