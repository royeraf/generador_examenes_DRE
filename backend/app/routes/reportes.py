"""Reportes e incidentes enviados por estudiantes, docentes y demás roles.

- Cualquier usuario autenticado puede crear un reporte y consultar los suyos.
- Los especialistas DRE (superusuarios) pueden listarlos, ver el resumen y
  atenderlos (cambiar estado y dejar una respuesta al usuario).
"""

import os
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Optional, Union
from uuid import uuid4

import filetype
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.api.dependencies import get_current_active_user, get_current_superuser
from app.core.database import get_db
from app.core.tz import ahora_peru
from app.models.estudiante import Estudiante
from app.models.reporte import Reporte, ReporteAdjunto
from app.models.usuario import Usuario
from app.schemas.pagination import PaginatedResponse
from app.schemas.reporte import (
    EstadoReporte,
    ReporteAdjuntoOut,
    ReporteCreate,
    ReporteOut,
    ReporteResumen,
    ReporteUpdate,
    SeveridadReporte,
    TipoReporte,
)

router = APIRouter()

# Tope anti-spam: un mismo usuario no puede enviar más de N reportes por hora.
MAX_REPORTES_POR_HORA = 10

# Adjuntos: capturas de pantalla o PDFs que ayuden a reproducir el problema.
_CARPETA_ADJUNTOS = os.getenv("REPORTES_UPLOAD_DIR", "").strip()
UPLOAD_DIR = (
    Path(_CARPETA_ADJUNTOS)
    if _CARPETA_ADJUNTOS
    else Path(__file__).resolve().parents[2] / "uploads" / "reportes"
)
MAX_ADJUNTOS_POR_REPORTE = 3
MAX_ADJUNTO_MB = 5
MAX_ADJUNTO_BYTES = MAX_ADJUNTO_MB * 1024 * 1024  # 5 MB por archivo
# nginx limita /api/ a 15 MB; el total deja margen para el multipart.
MAX_TOTAL_ADJUNTOS_BYTES = 13 * 1024 * 1024
MIMES_ADJUNTO_PERMITIDOS = {
    "image/png",
    "image/jpeg",
    "image/webp",
    "application/pdf",
}


def _es_estudiante(user: Union[Usuario, Estudiante]) -> bool:
    return isinstance(user, Estudiante)


def _filtro_autor(user: Union[Usuario, Estudiante]):
    if _es_estudiante(user):
        return Reporte.estudiante_id == user.id
    return Reporte.usuario_id == user.id


def _datos_reportante(user: Union[Usuario, Estudiante]) -> dict:
    """Snapshot de identidad y contexto organizacional del reportante."""
    nombre = " ".join(
        parte for parte in [getattr(user, "nombres", None), getattr(user, "apellidos", None)] if parte
    ).strip() or None
    identificador = getattr(user, "dni", None) or getattr(user, "codigo_estudiante", None)
    ie = getattr(user, "institucion_educativa", None)
    return {
        "reportante_nombre": nombre,
        "reportante_identificador": identificador,
        "reportante_rol": user.rol_codigo,
        "ie_nombre": getattr(ie, "nombre", None) if ie else None,
        "ugel_nombre": getattr(user, "ugel_nombre", None),
    }


def _es_autor(reporte: Reporte, user: Union[Usuario, Estudiante]) -> bool:
    if _es_estudiante(user):
        return reporte.estudiante_id == user.id
    return reporte.usuario_id == user.id


def _puede_ver_reporte(reporte: Reporte, user: Union[Usuario, Estudiante]) -> bool:
    return bool(getattr(user, "is_superuser", False)) or _es_autor(reporte, user)


def _nombre_original(file: UploadFile, extension: str) -> str:
    """Nombre visible saneado: sin rutas ni separadores del cliente."""
    crudo = (file.filename or f"adjunto.{extension}").replace("\\", "/").split("/")[-1]
    limpio = "".join(c for c in crudo if c.isprintable()).strip()
    return (limpio or f"adjunto.{extension}")[:255]


@router.post("", response_model=ReporteOut, status_code=201)
async def crear_reporte(
    payload: ReporteCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Union[Usuario, Estudiante] = Depends(get_current_active_user),
):
    """Registra un reporte o incidente del usuario autenticado."""
    desde = ahora_peru() - timedelta(hours=1)
    enviados = (
        await db.execute(
            select(func.count(Reporte.id)).where(
                _filtro_autor(current_user), Reporte.fecha_creacion >= desde
            )
        )
    ).scalar() or 0
    if enviados >= MAX_REPORTES_POR_HORA:
        raise HTTPException(
            status_code=429,
            detail="Has enviado varios reportes en la última hora. Espera un momento antes de enviar otro.",
        )

    datos = _datos_reportante(current_user)
    contacto = payload.contacto
    if not contacto:
        contacto = getattr(current_user, "email", None) or getattr(current_user, "telefono", None)

    reporte = Reporte(
        usuario_id=None if _es_estudiante(current_user) else current_user.id,
        estudiante_id=current_user.id if _es_estudiante(current_user) else None,
        tipo=payload.tipo,
        severidad=payload.severidad,
        asunto=payload.asunto,
        descripcion=payload.descripcion,
        contacto=contacto,
        ruta=payload.ruta,
        navegador=payload.navegador,
        estado="pendiente",
        **datos,
    )
    db.add(reporte)
    await db.flush()
    await db.refresh(reporte)
    return ReporteOut.model_validate(reporte)


@router.get("/mios", response_model=PaginatedResponse[ReporteOut])
async def mis_reportes(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: Union[Usuario, Estudiante] = Depends(get_current_active_user),
):
    """Historial de reportes del usuario, con la respuesta del equipo DRE."""
    filtro = _filtro_autor(current_user)
    total = (
        await db.execute(select(func.count(Reporte.id)).where(filtro))
    ).scalar() or 0
    rows = (
        await db.execute(
            select(Reporte)
            .where(filtro)
            .order_by(Reporte.fecha_creacion.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
    ).scalars().all()

    return PaginatedResponse[ReporteOut](
        items=[ReporteOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size if size else 0,
    )


@router.get("/resumen", response_model=ReporteResumen)
async def resumen_reportes(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_superuser),
):
    """Conteos para las tarjetas del panel de atención (solo DRE)."""
    rows = (
        await db.execute(
            select(Reporte.estado, func.count(Reporte.id)).group_by(Reporte.estado)
        )
    ).all()
    conteo = {estado: total for estado, total in rows}
    desde = ahora_peru() - timedelta(hours=24)
    ultimas_24h = (
        await db.execute(
            select(func.count(Reporte.id)).where(Reporte.fecha_creacion >= desde)
        )
    ).scalar() or 0

    return ReporteResumen(
        total=sum(conteo.values()),
        pendientes=conteo.get("pendiente", 0),
        en_revision=conteo.get("en_revision", 0),
        resueltos=conteo.get("resuelto", 0),
        descartados=conteo.get("descartado", 0),
        ultimas_24h=ultimas_24h,
    )


@router.get("", response_model=PaginatedResponse[ReporteOut])
async def listar_reportes(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    q: Optional[str] = Query(None, description="Buscar por asunto, descripción o reportante"),
    estado: Optional[EstadoReporte] = Query(None),
    tipo: Optional[TipoReporte] = Query(None),
    severidad: Optional[SeveridadReporte] = Query(None),
    rol: Optional[str] = Query(None, description="Rol del reportante"),
    fecha_desde: Optional[date] = Query(None),
    fecha_hasta: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_superuser),
):
    """Bandeja paginada de reportes para el equipo DRE."""
    filtros = []
    if estado:
        filtros.append(Reporte.estado == estado)
    if tipo:
        filtros.append(Reporte.tipo == tipo)
    if severidad:
        filtros.append(Reporte.severidad == severidad)
    if rol:
        filtros.append(Reporte.reportante_rol == rol)
    if fecha_desde:
        filtros.append(Reporte.fecha_creacion >= datetime.combine(fecha_desde, time.min))
    if fecha_hasta:
        filtros.append(Reporte.fecha_creacion <= datetime.combine(fecha_hasta, time.max))
    if q:
        term = f"%{q.strip()}%"
        filtros.append(
            or_(
                Reporte.asunto.ilike(term),
                Reporte.descripcion.ilike(term),
                Reporte.reportante_nombre.ilike(term),
                Reporte.reportante_identificador.ilike(term),
                Reporte.ie_nombre.ilike(term),
                Reporte.ugel_nombre.ilike(term),
            )
        )

    count_stmt = select(func.count(Reporte.id))
    data_stmt = select(Reporte)
    if filtros:
        count_stmt = count_stmt.where(*filtros)
        data_stmt = data_stmt.where(*filtros)

    total = (await db.execute(count_stmt)).scalar() or 0
    rows = (
        await db.execute(
            data_stmt.order_by(Reporte.fecha_creacion.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
    ).scalars().all()

    return PaginatedResponse[ReporteOut](
        items=[ReporteOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size if size else 0,
    )


@router.post(
    "/{reporte_id}/adjuntos",
    response_model=list[ReporteAdjuntoOut],
    status_code=201,
)
async def subir_adjuntos(
    reporte_id: int,
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: Union[Usuario, Estudiante] = Depends(get_current_active_user),
):
    """Adjunta capturas o PDFs a un reporte propio (máximo 3, 5 MB c/u, 13 MB total)."""
    reporte = await db.get(Reporte, reporte_id)
    if reporte is None:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")
    if not _es_autor(reporte, current_user):
        raise HTTPException(status_code=403, detail="No puedes adjuntar archivos a este reporte")

    existentes, bytes_existentes = (
        await db.execute(
            select(
                func.count(ReporteAdjunto.id),
                func.coalesce(func.sum(ReporteAdjunto.tamano), 0),
            ).where(ReporteAdjunto.reporte_id == reporte_id)
        )
    ).one()
    if existentes + len(files) > MAX_ADJUNTOS_POR_REPORTE:
        disponibles = max(0, MAX_ADJUNTOS_POR_REPORTE - existentes)
        raise HTTPException(
            status_code=400,
            detail=(
                f"Este reporte admite máximo {MAX_ADJUNTOS_POR_REPORTE} adjuntos. "
                f"Puedes subir {disponibles} más."
            ),
        )

    # Validar todos antes de escribir: si uno falla, no queda basura en disco.
    preparados = []
    for file in files:
        data = await file.read(MAX_ADJUNTO_BYTES + 1)
        await file.close()
        if not data:
            raise HTTPException(status_code=400, detail=f"El archivo «{file.filename}» está vacío")
        if len(data) > MAX_ADJUNTO_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"«{file.filename}» supera el máximo de {MAX_ADJUNTO_MB} MB por archivo",
            )
        tipo = filetype.guess(data)
        if tipo is None or tipo.mime not in MIMES_ADJUNTO_PERMITIDOS:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"«{file.filename}» no es un formato permitido. "
                    "Adjunta una imagen PNG/JPG/WEBP o un PDF."
                ),
            )
        extension = "jpg" if tipo.extension == "jpeg" else tipo.extension
        preparados.append((file, data, extension, tipo.mime))

    bytes_nuevos = sum(len(data) for _, data, _, _ in preparados)
    if bytes_existentes + bytes_nuevos > MAX_TOTAL_ADJUNTOS_BYTES:
        raise HTTPException(
            status_code=413,
            detail=(
                "Los adjuntos superan el máximo de 13 MB en total. "
                "Reduce el tamaño o la cantidad de archivos."
            ),
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    creados: list[ReporteAdjunto] = []
    escritos: list[Path] = []
    try:
        for file, data, extension, mime in preparados:
            nombre_guardado = f"{uuid4().hex}.{extension}"
            ruta = UPLOAD_DIR / nombre_guardado
            await run_in_threadpool(ruta.write_bytes, data)
            escritos.append(ruta)
            adjunto = ReporteAdjunto(
                reporte_id=reporte.id,
                nombre_original=_nombre_original(file, extension),
                nombre_guardado=nombre_guardado,
                mime=mime,
                tamano=len(data),
            )
            db.add(adjunto)
            creados.append(adjunto)
        await db.flush()
    except Exception:
        for ruta in escritos:
            ruta.unlink(missing_ok=True)
        raise

    return [ReporteAdjuntoOut.model_validate(a) for a in creados]


@router.get("/adjuntos/{adjunto_id}")
async def descargar_adjunto(
    adjunto_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Union[Usuario, Estudiante] = Depends(get_current_active_user),
):
    """Descarga un adjunto solo para su autor o para el equipo DRE."""
    adjunto = await db.get(ReporteAdjunto, adjunto_id)
    if adjunto is None:
        raise HTTPException(status_code=404, detail="Adjunto no encontrado")

    reporte = await db.get(Reporte, adjunto.reporte_id)
    if reporte is None or not _puede_ver_reporte(reporte, current_user):
        raise HTTPException(status_code=403, detail="No tienes acceso a este adjunto")

    nombre = Path(adjunto.nombre_guardado).name
    ruta = UPLOAD_DIR / nombre
    if nombre != adjunto.nombre_guardado or not ruta.is_file():
        raise HTTPException(status_code=404, detail="El archivo adjunto ya no está disponible")

    return FileResponse(
        ruta,
        media_type=adjunto.mime,
        filename=adjunto.nombre_original,
    )


@router.patch("/{reporte_id}", response_model=ReporteOut)
async def atender_reporte(
    reporte_id: int,
    payload: ReporteUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_superuser),
):
    """Cambia el estado y/o deja una respuesta visible para el reportante."""
    if payload.estado is None and payload.respuesta is None:
        raise HTTPException(status_code=400, detail="Indica un estado o una respuesta")

    reporte = await db.get(Reporte, reporte_id)
    if reporte is None:
        raise HTTPException(status_code=404, detail="Reporte no encontrado")

    if payload.respuesta is not None:
        reporte.respuesta = payload.respuesta

    if payload.estado is not None:
        reporte.estado = payload.estado
        if payload.estado == "pendiente":
            reporte.atendido_por_id = None
            reporte.atendido_por_nombre = None
            reporte.fecha_atencion = None
        else:
            reporte.atendido_por_id = current_user.id
            reporte.atendido_por_nombre = " ".join(
                parte for parte in [current_user.nombres, current_user.apellidos] if parte
            ).strip() or current_user.dni
            reporte.fecha_atencion = ahora_peru()

    await db.flush()
    await db.refresh(reporte)
    return ReporteOut.model_validate(reporte)
