"""Canales del tiempo real y reglas de autorización.

El cliente nunca decide a qué canal se suscribe: pide recursos (por ejemplo una
asignación) y el servidor deriva los canales permitidos. Esa lista viaja firmada
dentro del ticket, así que el socket no necesita revalidar permisos en cada
mensaje.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import AsignacionExamen
from app.models.enums import RolCodigo

log = logging.getLogger(__name__)

# Roles con visión global de la región.
ROLES_DRE = {
    RolCodigo.ESPECIALISTA_DRE_COMUNICACION.value,
    RolCodigo.ESPECIALISTA_DRE_MATEMATICA.value,
}

# Roles que gestionan su propia institución educativa.
ROLES_GESTOR_IE = {
    RolCodigo.DIRECTOR.value,
    RolCodigo.AUXILIAR.value,
}


def canal_usuario(usuario_id: int) -> str:
    return f"user:{usuario_id}"


def canal_asignacion(asignacion_id: int) -> str:
    return f"asignacion:{asignacion_id}"


def rol_autorizado(asignacion: AsignacionExamen, rol_codigo: str, usuario_id: int,
                   institucion_educativa_id: int | None) -> bool:
    """Misma regla que ``GET /examenes/asignaciones/{id}/resultados``.

    Se comparte con el endpoint HTTP para que el reporte y su canal en vivo no
    puedan divergir: si puedes abrir el modal, puedes escucharlo.
    """
    if asignacion.asignado_por_id == usuario_id:
        return True
    if rol_codigo in ROLES_DRE:
        return True
    if (
        rol_codigo in ROLES_GESTOR_IE
        and institucion_educativa_id is not None
        and asignacion.institucion_educativa_id == institucion_educativa_id
    ):
        return True
    return False


async def puede_ver_asignacion(
    db: AsyncSession,
    *,
    usuario_id: int,
    rol_codigo: str,
    institucion_educativa_id: int | None,
    asignacion_id: int,
) -> bool:
    result = await db.execute(
        select(AsignacionExamen).where(AsignacionExamen.id == asignacion_id)
    )
    asignacion = result.scalars().first()
    if asignacion is None:
        return False
    return rol_autorizado(
        asignacion,
        rol_codigo=rol_codigo,
        usuario_id=usuario_id,
        institucion_educativa_id=institucion_educativa_id,
    )


async def canales_autorizados(
    db: AsyncSession,
    *,
    usuario_id: int,
    rol_codigo: str,
    institucion_educativa_id: int | None,
    asignacion_ids: list[int],
    tiene_modulo_asignaciones: bool,
) -> list[str]:
    """Canales que este usuario puede escuchar ahora mismo."""
    canales = [canal_usuario(usuario_id)]
    if not tiene_modulo_asignaciones:
        return canales

    vistos: set[int] = set()
    for asignacion_id in asignacion_ids:
        if asignacion_id in vistos:
            continue
        vistos.add(asignacion_id)
        try:
            permitido = await puede_ver_asignacion(
                db,
                usuario_id=usuario_id,
                rol_codigo=rol_codigo,
                institucion_educativa_id=institucion_educativa_id,
                asignacion_id=asignacion_id,
            )
        except Exception:  # nunca romper el ticket por un id inválido
            log.exception("No se pudo validar la asignación %s", asignacion_id)
            permitido = False
        if permitido:
            canales.append(canal_asignacion(asignacion_id))
    return canales
