"""
Métricas scoped por rol del usuario autenticado.
"""
import logging
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case

from app.core.database import get_db
from app.core.tz import iso_peru, ahora_peru
from app.core.escala_cneb import clasificar, nota_a_nivel
from app.models.db_models import (
    ExamenLectura, ExamenMatematica,
    InstitucionEducativa, Ugel, AsignacionExamen,
    IntentoExamen, ProgresoEstudiante,
    PreguntaExamen, RespuestaIntento, Rol, Grado,
)
from app.models.estudiante import Estudiante
from app.models.ubigeo import Provincia
from app.models.usuario import Usuario
from app.models.enums import RolCodigo
from app.api.dependencies import get_current_active_user, require_modulo

router = APIRouter()

logger = logging.getLogger(__name__)

DRE_ROLES = {RolCodigo.ESPECIALISTA_DRE_COMUNICACION, RolCodigo.ESPECIALISTA_DRE_MATEMATICA}


@router.get("/resumen")
async def resumen_metricas(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_modulo("metricas")),
):
    """
    Métricas resumidas adaptadas al rol:
    - DRE: todo el sistema
    - UGEL: su UGEL
    - Director/Auxiliar: su IE
    - Docente: sus exámenes
    """
    rol = RolCodigo(current_user.rol_codigo)
    ugel_id = current_user.ugel_id
    ie_id = current_user.institucion_educativa_id
    docente_id = current_user.id

    # ── Base filters por rol ──────────────────────────────────────────────────
    if rol in DRE_ROLES:
        # DRE ve todo
        lec_filter = True
        mat_filter = True
        user_filter = True
    elif rol == RolCodigo.RESPONSABLE_UGEL and ugel_id:
        # UGEL ve sus IEs
        ie_ids_r = await db.execute(
            select(InstitucionEducativa.id).where(InstitucionEducativa.ugel_id == ugel_id)
        )
        ie_ids = [r[0] for r in ie_ids_r.all()]
        lec_filter = ExamenLectura.docente_id.in_(
            select(Usuario.id).where(Usuario.institucion_educativa_id.in_(ie_ids))
        )
        mat_filter = ExamenMatematica.docente_id.in_(
            select(Usuario.id).where(Usuario.institucion_educativa_id.in_(ie_ids))
        )
        user_filter = Usuario.institucion_educativa_id.in_(ie_ids)
    elif rol in {RolCodigo.DIRECTOR, RolCodigo.AUXILIAR} and ie_id:
        # IE ve sus docentes
        lec_filter = ExamenLectura.docente_id.in_(
            select(Usuario.id).where(Usuario.institucion_educativa_id == ie_id)
        )
        mat_filter = ExamenMatematica.docente_id.in_(
            select(Usuario.id).where(Usuario.institucion_educativa_id == ie_id)
        )
        user_filter = Usuario.institucion_educativa_id == ie_id
    else:
        # Docente: solo sus propios exámenes
        lec_filter = ExamenLectura.docente_id == docente_id
        mat_filter = ExamenMatematica.docente_id == docente_id
        user_filter = Usuario.id == docente_id

    # ── Conteos ───────────────────────────────────────────────────────────────
    async def count(model, filt):
        if filt is True:
            r = await db.execute(select(func.count()).select_from(model))
        else:
            r = await db.execute(select(func.count()).select_from(model).where(filt))
        return r.scalar() or 0

    total_lectura = await count(ExamenLectura, lec_filter)
    total_matematica = await count(ExamenMatematica, mat_filter)

    # Usuarios en scope
    if user_filter is True:
        r = await db.execute(select(func.count()).select_from(Usuario))
    else:
        r = await db.execute(select(func.count()).select_from(Usuario).where(user_filter))
    total_usuarios = r.scalar() or 0

    # UGELes e IEs (solo para DRE)
    total_ugeles = 0
    total_instituciones = 0
    if rol in DRE_ROLES:
        r = await db.execute(select(func.count()).select_from(Ugel).where(Ugel.is_active == True))
        total_ugeles = r.scalar() or 0
        r = await db.execute(select(func.count()).select_from(InstitucionEducativa).where(InstitucionEducativa.is_active == True))
        total_instituciones = r.scalar() or 0
    elif rol == RolCodigo.RESPONSABLE_UGEL and ugel_id:
        r = await db.execute(
            select(func.count()).select_from(InstitucionEducativa).where(
                InstitucionEducativa.ugel_id == ugel_id,
                InstitucionEducativa.is_active == True,
            )
        )
        total_instituciones = r.scalar() or 0

    # Asignaciones y completados (Fase 3)
    total_asignaciones = 0
    total_completados = 0
    try:
        if rol in {RolCodigo.DIRECTOR, RolCodigo.AUXILIAR} and ie_id:
            r = await db.execute(
                select(func.count()).select_from(AsignacionExamen).where(
                    AsignacionExamen.institucion_educativa_id == ie_id
                )
            )
            total_asignaciones = r.scalar() or 0
            r = await db.execute(
                select(func.count()).select_from(IntentoExamen).where(
                    IntentoExamen.estado == "completado",
                    IntentoExamen.asignacion_id.in_(
                        select(AsignacionExamen.id).where(
                            AsignacionExamen.institucion_educativa_id == ie_id
                        )
                    ),
                )
            )
            total_completados = r.scalar() or 0
        elif rol in DRE_ROLES:
            r = await db.execute(select(func.count()).select_from(AsignacionExamen))
            total_asignaciones = r.scalar() or 0
            r = await db.execute(
                select(func.count()).select_from(IntentoExamen).where(IntentoExamen.estado == "completado")
            )
            total_completados = r.scalar() or 0
        elif rol not in {RolCodigo.ESTUDIANTE, RolCodigo.RESPONSABLE_UGEL}:
            r = await db.execute(
                select(func.count()).select_from(AsignacionExamen).where(
                    AsignacionExamen.asignado_por_id == docente_id
                )
            )
            total_asignaciones = r.scalar() or 0
            r = await db.execute(
                select(func.count()).select_from(IntentoExamen).where(
                    IntentoExamen.estado == "completado",
                    IntentoExamen.asignacion_id.in_(
                        select(AsignacionExamen.id).where(
                            AsignacionExamen.asignado_por_id == docente_id
                        )
                    ),
                )
            )
            total_completados = r.scalar() or 0
    except Exception:
        pass  # tablas pueden no existir en migraciones anteriores

    # Exámenes recientes (últimos 5 de cada área, luego ordenar en Python)
    if lec_filter is True:
        r_lec = await db.execute(
            select(ExamenLectura).order_by(ExamenLectura.fecha_creacion.desc()).limit(5)
        )
    else:
        r_lec = await db.execute(
            select(ExamenLectura).where(lec_filter).order_by(ExamenLectura.fecha_creacion.desc()).limit(5)
        )
    recientes_lec = r_lec.scalars().all()

    if mat_filter is True:
        r_mat = await db.execute(
            select(ExamenMatematica).order_by(ExamenMatematica.fecha_creacion.desc()).limit(5)
        )
    else:
        r_mat = await db.execute(
            select(ExamenMatematica).where(mat_filter).order_by(ExamenMatematica.fecha_creacion.desc()).limit(5)
        )
    recientes_mat = r_mat.scalars().all()

    recientes_combinados = [
        {
            "id": e.id,
            "titulo": e.titulo or f"Examen {e.grado_nombre}",
            "grado": e.grado_nombre or "—",
            "area": "lectura",
            "fecha": iso_peru(e.fecha_creacion),
        }
        for e in recientes_lec
    ] + [
        {
            "id": e.id,
            "titulo": e.titulo or f"Examen {e.grado_nombre}",
            "grado": e.grado_nombre or "—",
            "area": "matematica",
            "fecha": iso_peru(e.fecha_creacion),
        }
        for e in recientes_mat
    ]
    
    recientes_combinados.sort(key=lambda x: x["fecha"] or "", reverse=True)
    recientes = recientes_combinados[:5]

    return {
        "total_examenes_lectura": total_lectura,
        "total_examenes_matematica": total_matematica,
        "total_examenes": total_lectura + total_matematica,
        "total_usuarios": total_usuarios,
        "total_ugeles": total_ugeles,
        "total_instituciones": total_instituciones,
        "total_asignaciones": total_asignaciones,
        "total_completados": total_completados,
        "recientes": recientes,
        "rol": rol.value,
    }


def _item_avance(id_, nombre, asignaciones, completados, ugel=None, provincia=None):
    """Normaliza una fila de avance (asignaciones vs. asignaciones con intento completado)."""
    asignaciones = int(asignaciones or 0)
    completados = int(completados or 0)
    pct = round((completados / asignaciones) * 100) if asignaciones else 0
    return {
        "id": id_,
        "nombre": nombre or "Sin nombre",
        "ugel": ugel,
        "provincia": provincia,
        "asignaciones": asignaciones,
        "completados": completados,
        "avance_pct": min(100, pct),
    }


@router.get("/distribucion")
async def distribucion_metricas(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_modulo("metricas")),
):
    """
    Distribuciones para los gráficos del dashboard, scoped por rol:
    - `avance_por_ugel`: avance de asignaciones por UGEL.
    - `avance_por_institucion`: avance de asignaciones por IE.
    - `estudiantes_por_institucion`: estudiantes activos por IE.

    El avance se calcula como asignaciones con al menos un intento
    completado sobre el total de asignaciones.
    """
    rol = RolCodigo(current_user.rol_codigo)
    ugel_id = current_user.ugel_id
    ie_id = current_user.institucion_educativa_id

    ugel_ids: list[int] | None = None
    ie_ids: list[int] | None = None
    docente_id: int | None = None

    if rol in DRE_ROLES:
        pass
    elif rol == RolCodigo.RESPONSABLE_UGEL and ugel_id:
        ugel_ids = [ugel_id]
    elif rol in {RolCodigo.DIRECTOR, RolCodigo.AUXILIAR} and ie_id:
        ie_ids = [ie_id]
    elif rol == RolCodigo.DOCENTE:
        docente_id = current_user.id
        if ie_id:
            ie_ids = [ie_id]
    else:
        return {
            "rol": rol.value,
            "avance_por_ugel": [],
            "avance_por_institucion": [],
            "estudiantes_por_institucion": [],
            "totales": {
                "asignaciones": 0,
                "completados": 0,
                "estudiantes": 0,
                "instituciones": 0,
            },
        }

    avance_por_ugel: list[dict] = []
    avance_por_institucion: list[dict] = []
    estudiantes_por_institucion: list[dict] = []

    # ── Scope de asignaciones ─────────────────────────────────────────────────
    filtros_asig = [AsignacionExamen.institucion_educativa_id.isnot(None)]
    if ie_ids is not None:
        filtros_asig.append(AsignacionExamen.institucion_educativa_id.in_(ie_ids))
    if ugel_ids is not None:
        filtros_asig.append(InstitucionEducativa.ugel_id.in_(ugel_ids))
    if docente_id is not None:
        filtros_asig.append(AsignacionExamen.asignado_por_id == docente_id)

    try:
        # ── Avance por UGEL ───────────────────────────────────────────────────
        # La DRE ve todas las UGELes activas, incluidas las que aún no tienen
        # asignaciones (0 %), para evidenciar brechas de cobertura.
        if rol in DRE_ROLES:
            stmt_ugel = (
                select(
                    Ugel.id,
                    Ugel.nombre,
                    Provincia.nombre.label("provincia"),
                    func.count(func.distinct(AsignacionExamen.id)).label("asignaciones"),
                    func.count(func.distinct(IntentoExamen.asignacion_id)).label("completados"),
                )
                .select_from(Ugel)
                .outerjoin(Provincia, Ugel.provincia_id == Provincia.id)
                .outerjoin(InstitucionEducativa, InstitucionEducativa.ugel_id == Ugel.id)
                .outerjoin(
                    AsignacionExamen,
                    AsignacionExamen.institucion_educativa_id == InstitucionEducativa.id,
                )
                .outerjoin(
                    IntentoExamen,
                    (IntentoExamen.asignacion_id == AsignacionExamen.id)
                    & (IntentoExamen.estado == "completado"),
                )
                .where(Ugel.is_active == True)
                .group_by(Ugel.id, Ugel.nombre, Provincia.nombre)
                .order_by(Ugel.nombre)
            )
        else:
            stmt_ugel = (
                select(
                    Ugel.id,
                    Ugel.nombre,
                    Provincia.nombre.label("provincia"),
                    func.count(func.distinct(AsignacionExamen.id)).label("asignaciones"),
                    func.count(func.distinct(IntentoExamen.asignacion_id)).label("completados"),
                )
                .select_from(AsignacionExamen)
                .join(InstitucionEducativa, AsignacionExamen.institucion_educativa_id == InstitucionEducativa.id)
                .join(Ugel, InstitucionEducativa.ugel_id == Ugel.id)
                .outerjoin(Provincia, Ugel.provincia_id == Provincia.id)
                .outerjoin(
                    IntentoExamen,
                    (IntentoExamen.asignacion_id == AsignacionExamen.id)
                    & (IntentoExamen.estado == "completado"),
                )
                .where(*filtros_asig)
                .group_by(Ugel.id, Ugel.nombre, Provincia.nombre)
                .order_by(Ugel.nombre)
            )
        filas_ugel = (await db.execute(stmt_ugel)).all()
        avance_por_ugel = [
            _item_avance(f[0], f[1], f[3], f[4], provincia=f[2]) for f in filas_ugel
        ]

        # ── Avance por institución ────────────────────────────────────────────
        stmt_ie = (
            select(
                InstitucionEducativa.id,
                InstitucionEducativa.nombre,
                Ugel.nombre.label("ugel"),
                Provincia.nombre.label("provincia"),
                func.count(func.distinct(AsignacionExamen.id)).label("asignaciones"),
                func.count(func.distinct(IntentoExamen.asignacion_id)).label("completados"),
            )
            .select_from(AsignacionExamen)
            .join(InstitucionEducativa, AsignacionExamen.institucion_educativa_id == InstitucionEducativa.id)
            .join(Ugel, InstitucionEducativa.ugel_id == Ugel.id)
            .outerjoin(Provincia, Ugel.provincia_id == Provincia.id)
            .outerjoin(
                IntentoExamen,
                (IntentoExamen.asignacion_id == AsignacionExamen.id)
                & (IntentoExamen.estado == "completado"),
            )
            .where(*filtros_asig)
            .group_by(InstitucionEducativa.id, InstitucionEducativa.nombre, Ugel.nombre, Provincia.nombre)
            .order_by(func.count(func.distinct(AsignacionExamen.id)).desc(), InstitucionEducativa.nombre)
        )
        filas_ie = (await db.execute(stmt_ie)).all()
        avance_por_institucion = [
            _item_avance(f[0], f[1], f[4], f[5], ugel=f[2], provincia=f[3]) for f in filas_ie
        ]
    except Exception:
        # Tablas de la fase 3 pueden no existir en instalaciones antiguas.
        logger.exception("No se pudo calcular el avance por UGEL/institución")
        avance_por_ugel = []
        avance_por_institucion = []

    # ── Estudiantes por institución ───────────────────────────────────────────
    # Un docente sin IE asignada no puede ver estudiantes.
    if not (rol == RolCodigo.DOCENTE and ie_id is None):
        try:
            filtros_est = [
                Estudiante.is_active == True,
                Estudiante.institucion_educativa_id.isnot(None),
            ]
            if ie_ids is not None:
                filtros_est.append(Estudiante.institucion_educativa_id.in_(ie_ids))
            if ugel_ids is not None:
                filtros_est.append(InstitucionEducativa.ugel_id.in_(ugel_ids))

            stmt_est = (
                select(
                    InstitucionEducativa.id,
                    InstitucionEducativa.nombre,
                    Ugel.nombre.label("ugel"),
                    Provincia.nombre.label("provincia"),
                    func.count(Estudiante.id).label("estudiantes"),
                )
                .select_from(Estudiante)
                .join(InstitucionEducativa, Estudiante.institucion_educativa_id == InstitucionEducativa.id)
                .join(Ugel, InstitucionEducativa.ugel_id == Ugel.id)
                .outerjoin(Provincia, Ugel.provincia_id == Provincia.id)
                .where(*filtros_est)
                .group_by(InstitucionEducativa.id, InstitucionEducativa.nombre, Ugel.nombre, Provincia.nombre)
                .order_by(func.count(Estudiante.id).desc(), InstitucionEducativa.nombre)
            )
            filas_est = (await db.execute(stmt_est)).all()
            estudiantes_por_institucion = [
                {
                    "id": f[0],
                    "nombre": f[1] or "Sin nombre",
                    "ugel": f[2],
                    "provincia": f[3],
                    "estudiantes": int(f[4] or 0),
                }
                for f in filas_est
            ]
        except Exception:
            logger.exception("No se pudo calcular los estudiantes por institución")
            estudiantes_por_institucion = []

    return {
        "rol": rol.value,
        "avance_por_ugel": avance_por_ugel,
        "avance_por_institucion": avance_por_institucion,
        "estudiantes_por_institucion": estudiantes_por_institucion,
        "totales": {
            "asignaciones": sum(a["asignaciones"] for a in avance_por_ugel),
            "completados": sum(a["completados"] for a in avance_por_ugel),
            "estudiantes": sum(e["estudiantes"] for e in estudiantes_por_institucion),
            "instituciones": len(estudiantes_por_institucion),
        },
    }


# ─── Métricas académicas: promedios, niveles de logro y dominio de desempeños ──

_NIVELES_4 = ["pre_inicio", "inicio", "proceso", "satisfactorio"]
_CNEB_A_4NIVELES = {"AD": "satisfactorio", "A": "proceso", "B": "inicio", "C": "pre_inicio"}
_AREA_METRICA = {"lectura": "comunicacion", "matematica": "matematica"}


def _promedio_academico(filas: list[dict]) -> dict:
    """Promedio de puntaje/nota y nivel CNEB para un conjunto de intentos."""
    puntajes = [f["puntaje"] for f in filas if f["puntaje"] is not None]
    notas = [f["nota"] for f in filas if f["nota"] is not None]
    if not puntajes:
        return {
            "evaluados": len(filas),
            "puntaje_promedio": None,
            "nota_promedio": None,
            "nivel_cneb": None,
        }
    puntaje_promedio = round(sum(puntajes) / len(puntajes), 2)
    nota_promedio = round(sum(notas) / len(notas), 2) if notas else None
    return {
        "evaluados": len(filas),
        "puntaje_promedio": puntaje_promedio,
        "nota_promedio": nota_promedio,
        "nivel_cneb": clasificar(puntaje_promedio)["nivel_cneb"],
    }


@router.get("/academico")
async def metricas_academicas(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_modulo("metricas")),
):
    """Rendimiento académico consolidado y scoped por rol.

    Devuelve, para el ámbito del usuario autenticado:
    - Promedios de puntaje y nota vigesimal por área (Comunicación / Matemática).
    - Distribución de estudiantes por nivel de logro CNEB (último intento por
      asignación y estudiante).
    - Dominio acumulado por desempeño CNEB, calculado sobre todas las respuestas
      calificadas de los intentos completados.

    El scope replica el de las demás métricas: DRE ve todo el sistema, UGEL sus
    instituciones, director/auxiliar su IE y docente únicamente sus asignaciones.
    """
    rol = RolCodigo(current_user.rol_codigo)
    ugel_id = current_user.ugel_id
    ie_id = current_user.institucion_educativa_id
    DRE_ROLES = {RolCodigo.ESPECIALISTA_DRE_COMUNICACION, RolCodigo.ESPECIALISTA_DRE_MATEMATICA}
    GESTORES_IE = {RolCodigo.DIRECTOR, RolCodigo.AUXILIAR}

    condiciones = []
    if rol in DRE_ROLES:
        pass
    elif rol == RolCodigo.RESPONSABLE_UGEL and ugel_id:
        ie_ids_r = await db.execute(
            select(InstitucionEducativa.id).where(InstitucionEducativa.ugel_id == ugel_id)
        )
        condiciones.append(
            AsignacionExamen.institucion_educativa_id.in_([r[0] for r in ie_ids_r.all()])
        )
    elif rol in GESTORES_IE and ie_id:
        condiciones.append(AsignacionExamen.institucion_educativa_id == ie_id)
    else:
        condiciones.append(AsignacionExamen.asignado_por_id == current_user.id)

    asig_q = select(AsignacionExamen.id, AsignacionExamen.tipo_examen)
    if condiciones:
        asig_q = asig_q.where(*condiciones)
    asignaciones = (await db.execute(asig_q)).all()
    asig_area = {f[0]: _AREA_METRICA.get(f[1], f[1]) for f in asignaciones}
    asig_ids = list(asig_area)

    vacio = {
        "rol": rol.value,
        "total_evaluados": 0,
        "promedios": {
            "general": _promedio_academico([]),
            "comunicacion": _promedio_academico([]),
            "matematica": _promedio_academico([]),
        },
        "distribucion_niveles": {**{n: 0 for n in _NIVELES_4}, "total": 0},
        "dominio_desempenos": {"comunicacion": [], "matematica": []},
    }
    if not asig_ids:
        return vacio

    # Último intento completado por (asignación, estudiante): base de promedios
    # y de la distribución de niveles, para no sobrerrepresentar a quien repite.
    intentos_r = await db.execute(
        select(
            IntentoExamen.asignacion_id,
            IntentoExamen.estudiante_id,
            IntentoExamen.numero_intento,
            IntentoExamen.puntaje_total,
            IntentoExamen.nota_vigesimal,
            IntentoExamen.nivel_cneb,
        )
        .where(
            IntentoExamen.asignacion_id.in_(asig_ids),
            IntentoExamen.estado == "completado",
        )
        .order_by(
            IntentoExamen.asignacion_id,
            IntentoExamen.estudiante_id,
            IntentoExamen.numero_intento.desc(),
        )
    )
    ultimos: dict = {}
    for asig_id, est_id, _num, puntaje, nota, nivel_cneb in intentos_r.all():
        clave = (asig_id, est_id)
        if clave in ultimos:
            continue
        ultimos[clave] = {
            "estudiante_id": est_id,
            "area": asig_area.get(asig_id),
            "puntaje": puntaje,
            "nota": nota,
            "nivel_cneb": nivel_cneb,
        }

    filas = list(ultimos.values())
    distribucion = {n: 0 for n in _NIVELES_4}
    for fila in filas:
        cneb = fila["nivel_cneb"] or (
            nota_a_nivel(fila["nota"]) if fila["nota"] is not None else None
        )
        nivel = _CNEB_A_4NIVELES.get(cneb)
        if nivel:
            distribucion[nivel] += 1

    # Dominio acumulado por desempeño: todas las respuestas calificadas.
    area_expr = case(
        (PreguntaExamen.examen_lectura_id.isnot(None), "comunicacion"),
        else_="matematica",
    )
    dominio_r = await db.execute(
        select(
            area_expr.label("area"),
            PreguntaExamen.desempeno_codigo,
            func.max(PreguntaExamen.desempeno_descripcion),
            func.count(RespuestaIntento.id),
            func.sum(case((RespuestaIntento.es_correcta == True, 1), else_=0)),
        )
        .select_from(RespuestaIntento)
        .join(PreguntaExamen, PreguntaExamen.id == RespuestaIntento.pregunta_id)
        .join(IntentoExamen, IntentoExamen.id == RespuestaIntento.intento_id)
        .where(
            IntentoExamen.asignacion_id.in_(asig_ids),
            IntentoExamen.estado == "completado",
            PreguntaExamen.desempeno_codigo.isnot(None),
            PreguntaExamen.desempeno_codigo != "",
        )
        .group_by(area_expr, PreguntaExamen.desempeno_codigo)
        .order_by(area_expr, PreguntaExamen.desempeno_codigo)
    )
    dominio = {"comunicacion": [], "matematica": []}
    for area, codigo, descripcion, total, correctas in dominio_r.all():
        total = int(total or 0)
        correctas = int(correctas or 0)
        porcentaje = round((correctas / total * 100) if total else 0, 2)
        dominio.setdefault(area, []).append({
            "desempeno_codigo": codigo,
            "desempeno_descripcion": descripcion,
            "total_preguntas": total,
            "correctas": correctas,
            "porcentaje": porcentaje,
            "nivel_cneb": nota_a_nivel(clasificar(porcentaje)["nota_vigesimal"])
            if total else None,
        })

    return {
        "rol": rol.value,
        "total_evaluados": len({f["estudiante_id"] for f in filas}),
        "promedios": {
            "general": _promedio_academico(filas),
            "comunicacion": _promedio_academico(
                [f for f in filas if f["area"] == "comunicacion"]
            ),
            "matematica": _promedio_academico(
                [f for f in filas if f["area"] == "matematica"]
            ),
        },
        "distribucion_niveles": {**distribucion, "total": sum(distribucion.values())},
        "dominio_desempenos": dominio,
    }


# ─── Panel de control: payload único y adaptado a cada rol ────────────────────

_MESES_ES = ("Ene", "Feb", "Mar", "Abr", "May", "Jun",
             "Jul", "Ago", "Set", "Oct", "Nov", "Dic")


def _avance_pct(completados: int, total: int) -> int:
    if not total:
        return 0
    return min(100, round((completados / total) * 100))


def _estado_cobertura(pct: int) -> str:
    if pct >= 75:
        return "avanzado"
    if pct >= 40:
        return "en_proceso"
    if pct > 0:
        return "inicial"
    return "sin_actividad"


def _nombre_usuario(nombres, apellidos) -> str:
    return " ".join(p for p in (nombres, apellidos) if p) or "Docente sin nombre"


def _ultimos_meses(cantidad: int = 6) -> list[tuple[int, int]]:
    ahora = ahora_peru()
    meses: list[tuple[int, int]] = []
    anio, mes = ahora.year, ahora.month
    for _ in range(cantidad):
        meses.append((anio, mes))
        mes -= 1
        if mes == 0:
            mes = 12
            anio -= 1
    return list(reversed(meses))


def _item_cobertura(
    id_, nombre, *, detalle=None, instituciones=0, docentes=0, estudiantes=0,
    examenes: int | None = None, asignaciones=0, completados=0,
    participantes: int | None = None, nota_promedio: float | None = None,
    area: str | None = None,
) -> dict:
    pct = _avance_pct(completados, asignaciones or participantes or 0)
    return {
        "id": id_,
        "nombre": nombre or "Sin nombre",
        "detalle": detalle,
        "instituciones": int(instituciones or 0),
        "docentes": int(docentes or 0),
        "estudiantes": int(estudiantes or 0),
        "examenes": examenes,
        "asignaciones": int(asignaciones or 0),
        "completados": int(completados or 0),
        "participantes": participantes,
        "nota_promedio": nota_promedio,
        "area": area,
        "avance_pct": pct,
        "estado": _estado_cobertura(pct),
    }


@router.get("/panel")
async def panel_metricas(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_modulo("metricas")),
):
    """Panel de control unificado, calculado y recortado según el rol.

    Devuelve un único payload con el contexto del ámbito, los indicadores que
    importan a ese rol, la evolución mensual, el estado de las evaluaciones y
    la cobertura de las entidades que el usuario puede gestionar.
    """
    rol = RolCodigo(current_user.rol_codigo)
    ugel_id = current_user.ugel_id
    ie_id = current_user.institucion_educativa_id
    docente_id = current_user.id

    es_dre = rol in DRE_ROLES
    es_ugel = rol == RolCodigo.RESPONSABLE_UGEL
    es_ie = rol in {RolCodigo.DIRECTOR, RolCodigo.AUXILIAR}
    es_docente = rol == RolCodigo.DOCENTE

    ie_ids: list[int] | None = None
    if es_ugel and ugel_id:
        filas_ie = await db.execute(
            select(InstitucionEducativa.id).where(
                InstitucionEducativa.ugel_id == ugel_id,
            )
        )
        ie_ids = [f[0] for f in filas_ie.all()]
    elif es_ie and ie_id:
        ie_ids = [ie_id]
    elif es_docente and ie_id:
        ie_ids = [ie_id]

    # ── Contexto del ámbito ───────────────────────────────────────────────────
    if es_dre:
        alcance = {
            "tipo": "dre",
            "etiqueta": "Visión regional",
            "nombre": "Dirección Regional de Educación Huánuco",
            "contexto": "Consolidado de todas las UGEL e instituciones educativas",
        }
    elif es_ugel and ugel_id:
        fila = (await db.execute(
            select(Ugel.nombre, Provincia.nombre)
            .select_from(Ugel)
            .outerjoin(Provincia, Ugel.provincia_id == Provincia.id)
            .where(Ugel.id == ugel_id)
        )).first()
        alcance = {
            "tipo": "ugel",
            "etiqueta": "Ámbito UGEL",
            "nombre": fila[0] if fila else "UGEL sin asignar",
            "contexto": f"Provincia de {fila[1]}" if fila and fila[1] else "Jurisdicción UGEL",
        }
    elif es_ie and ie_id:
        fila = (await db.execute(
            select(InstitucionEducativa.nombre, Ugel.nombre, Provincia.nombre)
            .select_from(InstitucionEducativa)
            .join(Ugel, InstitucionEducativa.ugel_id == Ugel.id)
            .outerjoin(Provincia, Ugel.provincia_id == Provincia.id)
            .where(InstitucionEducativa.id == ie_id)
        )).first()
        if fila:
            contexto = " · ".join(p for p in (fila[1], fila[2]) if p) or "Institución educativa"
            alcance = {
                "tipo": "ie",
                "etiqueta": "Mi institución",
                "nombre": fila[0],
                "contexto": contexto,
            }
        else:
            alcance = {
                "tipo": "ie",
                "etiqueta": "Mi institución",
                "nombre": "Institución educativa",
                "contexto": "Sin datos organizacionales",
            }
    elif es_ugel:
        alcance = {
            "tipo": "ugel",
            "etiqueta": "Ámbito UGEL",
            "nombre": "UGEL sin asignar",
            "contexto": "Tu cuenta aún no tiene una UGEL asignada",
        }
    elif es_ie:
        alcance = {
            "tipo": "ie",
            "etiqueta": "Mi institución",
            "nombre": "Institución sin asignar",
            "contexto": "Tu cuenta aún no tiene una institución educativa asignada",
        }
    else:
        nombre = _nombre_usuario(current_user.nombres, current_user.apellidos)
        fila = None
        if ie_id:
            fila = (await db.execute(
                select(InstitucionEducativa.nombre, Ugel.nombre, Provincia.nombre)
                .select_from(InstitucionEducativa)
                .join(Ugel, InstitucionEducativa.ugel_id == Ugel.id)
                .outerjoin(Provincia, Ugel.provincia_id == Provincia.id)
                .where(InstitucionEducativa.id == ie_id)
            )).first()
        contexto = " · ".join(p for p in ((fila[0] if fila else None), (fila[1] if fila else None)) if p)
        alcance = {
            "tipo": "docente",
            "etiqueta": "Mi espacio de trabajo",
            "nombre": nombre,
            "contexto": contexto or "Docente sin institución asignada",
        }

    # ── Filtros de alcance ────────────────────────────────────────────────────
    ie_scope = ie_ids if ie_ids is not None else []
    ie_sentinel = ie_scope or [-1]

    if es_dre:
        lec_filter = True
        mat_filter = True
    elif es_docente:
        lec_filter = ExamenLectura.docente_id == docente_id
        mat_filter = ExamenMatematica.docente_id == docente_id
    else:
        lec_filter = ExamenLectura.docente_id.in_(
            select(Usuario.id).where(Usuario.institucion_educativa_id.in_(ie_sentinel))
        )
        mat_filter = ExamenMatematica.docente_id.in_(
            select(Usuario.id).where(Usuario.institucion_educativa_id.in_(ie_sentinel))
        )

    if es_dre:
        asig_filter = None
    elif es_docente:
        asig_filter = AsignacionExamen.asignado_por_id == docente_id
    else:
        asig_filter = AsignacionExamen.institucion_educativa_id.in_(ie_sentinel)

    # ── Conteos base ──────────────────────────────────────────────────────────
    async def count_model(model, filt):
        stmt = select(func.count()).select_from(model)
        if filt is not None and filt is not True:
            stmt = stmt.where(filt)
        return (await db.execute(stmt)).scalar() or 0

    total_lectura = await count_model(ExamenLectura, lec_filter)
    total_matematica = await count_model(ExamenMatematica, mat_filter)

    # Las asignaciones se agrupan en SQL para no traer una fila por entidad.
    asig_group_stmt = (
        select(AsignacionExamen.tipo_examen, func.count(AsignacionExamen.id))
        .group_by(AsignacionExamen.tipo_examen)
    )
    if asig_filter is not None:
        asig_group_stmt = asig_group_stmt.where(asig_filter)
    asig_por_tipo = {
        fila[0]: int(fila[1] or 0)
        for fila in (await db.execute(asig_group_stmt)).all()
    }
    asig_lectura = asig_por_tipo.get("lectura", 0)
    asig_matematica = asig_por_tipo.get("matematica", 0)
    total_asignaciones = asig_lectura + asig_matematica

    # Estado real de cada asignación (una asignación se cuenta una sola vez).
    completadas = en_progreso = sin_iniciar = 0
    if total_asignaciones:
        asig_scope_subq = select(AsignacionExamen.id)
        if asig_filter is not None:
            asig_scope_subq = asig_scope_subq.where(asig_filter)

        flags_subq = (
            select(
                IntentoExamen.asignacion_id.label("asignacion_id"),
                func.max(case((IntentoExamen.estado == "completado", 1), else_=0)).label("completada"),
                func.max(case((IntentoExamen.estado == "en_progreso", 1), else_=0)).label("en_progreso"),
            )
            .where(IntentoExamen.asignacion_id.in_(asig_scope_subq))
            .group_by(IntentoExamen.asignacion_id)
            .subquery()
        )
        fila_estado = (await db.execute(
            select(
                func.coalesce(func.sum(flags_subq.c.completada), 0),
                func.coalesce(func.sum(case(
                    ((flags_subq.c.completada == 0) & (flags_subq.c.en_progreso == 1), 1),
                    else_=0,
                )), 0),
            ).select_from(flags_subq)
        )).first()
        if fila_estado:
            completadas = int(fila_estado[0] or 0)
            en_progreso = int(fila_estado[1] or 0)
        sin_iniciar = max(0, total_asignaciones - completadas - en_progreso)

    avance_pct = _avance_pct(completadas, total_asignaciones)

    # ── Instituciones, UGEL y personas en el ámbito ──────────────────────────
    if es_dre:
        total_ugeles = (await db.execute(
            select(func.count()).select_from(Ugel).where(Ugel.is_active == True)
        )).scalar() or 0
        total_instituciones = (await db.execute(
            select(func.count()).select_from(InstitucionEducativa).where(
                InstitucionEducativa.is_active == True
            )
        )).scalar() or 0
    elif es_ugel:
        total_ugeles = 1 if ugel_id else 0
        total_instituciones = (await db.execute(
            select(func.count()).select_from(InstitucionEducativa).where(
                InstitucionEducativa.ugel_id == ugel_id,
                InstitucionEducativa.is_active == True,
            )
        )).scalar() or 0
    else:
        total_ugeles = 0
        total_instituciones = 1 if ie_id else 0

    if es_docente:
        total_docentes = 1
    else:
        doc_q = (
            select(func.count(Usuario.id))
            .select_from(Usuario)
            .join(Rol, Rol.id == Usuario.rol_id)
            .where(Rol.codigo == RolCodigo.DOCENTE.value, Usuario.is_active == True)
        )
        if es_ugel or es_ie:
            doc_q = doc_q.where(Usuario.institucion_educativa_id.in_(ie_sentinel))
        total_docentes = (await db.execute(doc_q)).scalar() or 0

    if es_docente:
        asig_docente_subq = select(AsignacionExamen.id).where(
            AsignacionExamen.asignado_por_id == docente_id
        )
        total_estudiantes = (await db.execute(
            select(func.count(func.distinct(IntentoExamen.estudiante_id))).where(
                IntentoExamen.asignacion_id.in_(asig_docente_subq)
            )
        )).scalar() or 0
    else:
        est_q = select(func.count(Estudiante.id)).select_from(Estudiante).where(
            Estudiante.is_active == True
        )
        if es_ugel or es_ie:
            est_q = est_q.where(Estudiante.institucion_educativa_id.in_(ie_sentinel))
        total_estudiantes = (await db.execute(est_q)).scalar() or 0

    # ── Evolución mensual de exámenes generados ──────────────────────────────
    meses = _ultimos_meses(6)
    inicio = datetime(meses[0][0], meses[0][1], 1)
    tendencia_map: dict[str, dict[str, int]] = {
        f"{anio:04d}-{mes:02d}": {"lectura": 0, "matematica": 0}
        for anio, mes in meses
    }

    def acumular(filas, area: str):
        for (fecha,) in filas:
            if not fecha:
                continue
            clave = f"{fecha.year:04d}-{fecha.month:02d}"
            if clave in tendencia_map:
                tendencia_map[clave][area] += 1

    stmt_lec_fechas = select(ExamenLectura.fecha_creacion).where(
        ExamenLectura.fecha_creacion >= inicio
    )
    if lec_filter is not True:
        stmt_lec_fechas = stmt_lec_fechas.where(lec_filter)
    acumular((await db.execute(stmt_lec_fechas)).all(), "lectura")

    stmt_mat_fechas = select(ExamenMatematica.fecha_creacion).where(
        ExamenMatematica.fecha_creacion >= inicio
    )
    if mat_filter is not True:
        stmt_mat_fechas = stmt_mat_fechas.where(mat_filter)
    acumular((await db.execute(stmt_mat_fechas)).all(), "matematica")

    tendencia = []
    for anio, mes in meses:
        clave = f"{anio:04d}-{mes:02d}"
        valores = tendencia_map[clave]
        tendencia.append({
            "periodo": clave,
            "etiqueta": _MESES_ES[mes - 1],
            "lectura": valores["lectura"],
            "matematica": valores["matematica"],
            "total": valores["lectura"] + valores["matematica"],
        })

    # ── Cobertura por entidad según el rol ────────────────────────────────────
    cobertura_titulo = "Cobertura por UGEL"
    cobertura_subtitulo = "Avance de las evaluaciones en cada unidad de gestión."
    cobertura_items: list[dict] = []

    if es_dre:
        filas = (await db.execute(
            select(
                Ugel.id,
                Ugel.nombre,
                Provincia.nombre,
                func.count(func.distinct(InstitucionEducativa.id)),
                func.count(func.distinct(AsignacionExamen.id)),
                func.count(func.distinct(IntentoExamen.asignacion_id)),
            )
            .select_from(Ugel)
            .outerjoin(Provincia, Ugel.provincia_id == Provincia.id)
            .outerjoin(
                InstitucionEducativa,
                (InstitucionEducativa.ugel_id == Ugel.id)
                & (InstitucionEducativa.is_active == True),
            )
            .outerjoin(
                AsignacionExamen,
                AsignacionExamen.institucion_educativa_id == InstitucionEducativa.id,
            )
            .outerjoin(
                IntentoExamen,
                (IntentoExamen.asignacion_id == AsignacionExamen.id)
                & (IntentoExamen.estado == "completado"),
            )
            .where(Ugel.is_active == True)
            .group_by(Ugel.id, Ugel.nombre, Provincia.nombre)
        )).all()

        docentes_por_ugel = dict((await db.execute(
            select(
                InstitucionEducativa.ugel_id,
                func.count(Usuario.id),
            )
            .select_from(Usuario)
            .join(Rol, Rol.id == Usuario.rol_id)
            .join(
                InstitucionEducativa,
                InstitucionEducativa.id == Usuario.institucion_educativa_id,
            )
            .where(
                Rol.codigo == RolCodigo.DOCENTE.value,
                Usuario.is_active == True,
            )
            .group_by(InstitucionEducativa.ugel_id)
        )).all())
        estudiantes_por_ugel = dict((await db.execute(
            select(
                InstitucionEducativa.ugel_id,
                func.count(Estudiante.id),
            )
            .select_from(Estudiante)
            .join(
                InstitucionEducativa,
                InstitucionEducativa.id == Estudiante.institucion_educativa_id,
            )
            .where(Estudiante.is_active == True)
            .group_by(InstitucionEducativa.ugel_id)
        )).all())

        for id_, nombre, provincia, instituciones, asignaciones, completados in filas:
            cobertura_items.append(_item_cobertura(
                id_, nombre,
                detalle=provincia,
                instituciones=instituciones,
                docentes=docentes_por_ugel.get(id_, 0),
                estudiantes=estudiantes_por_ugel.get(id_, 0),
                asignaciones=asignaciones,
                completados=completados,
            ))
        cobertura_items.sort(key=lambda x: (-x["avance_pct"], -x["asignaciones"], x["nombre"]))

    elif es_ugel and ugel_id:
        cobertura_titulo = "Cobertura por institución"
        cobertura_subtitulo = "Instituciones educativas de tu UGEL y su nivel de avance."
        filas = (await db.execute(
            select(
                InstitucionEducativa.id,
                InstitucionEducativa.nombre,
                func.count(func.distinct(AsignacionExamen.id)),
                func.count(func.distinct(IntentoExamen.asignacion_id)),
            )
            .select_from(InstitucionEducativa)
            .outerjoin(
                AsignacionExamen,
                AsignacionExamen.institucion_educativa_id == InstitucionEducativa.id,
            )
            .outerjoin(
                IntentoExamen,
                (IntentoExamen.asignacion_id == AsignacionExamen.id)
                & (IntentoExamen.estado == "completado"),
            )
            .where(
                InstitucionEducativa.ugel_id == ugel_id,
                InstitucionEducativa.is_active == True,
            )
            .group_by(InstitucionEducativa.id, InstitucionEducativa.nombre)
        )).all()
        ids_ie = [f[0] for f in filas]

        docentes_por_ie = dict((await db.execute(
            select(Usuario.institucion_educativa_id, func.count(Usuario.id))
            .select_from(Usuario)
            .join(Rol, Rol.id == Usuario.rol_id)
            .where(
                Usuario.institucion_educativa_id.in_(ids_ie or [-1]),
                Rol.codigo == RolCodigo.DOCENTE.value,
                Usuario.is_active == True,
            )
            .group_by(Usuario.institucion_educativa_id)
        )).all())
        estudiantes_por_ie = dict((await db.execute(
            select(Estudiante.institucion_educativa_id, func.count(Estudiante.id))
            .select_from(Estudiante)
            .where(
                Estudiante.institucion_educativa_id.in_(ids_ie or [-1]),
                Estudiante.is_active == True,
            )
            .group_by(Estudiante.institucion_educativa_id)
        )).all())

        for id_, nombre, asignaciones, completados in filas:
            cobertura_items.append(_item_cobertura(
                id_, nombre,
                docentes=docentes_por_ie.get(id_, 0),
                estudiantes=estudiantes_por_ie.get(id_, 0),
                asignaciones=asignaciones,
                completados=completados,
            ))
        cobertura_items.sort(key=lambda x: (-x["avance_pct"], -x["asignaciones"], x["nombre"]))

    elif es_ie and ie_id:
        cobertura_titulo = "Actividad docente"
        cobertura_subtitulo = "Evaluaciones generadas y avance de cada docente de tu institución."
        docentes = (await db.execute(
            select(Usuario.id, Usuario.nombres, Usuario.apellidos)
            .select_from(Usuario)
            .join(Rol, Rol.id == Usuario.rol_id)
            .where(
                Usuario.institucion_educativa_id == ie_id,
                Rol.codigo == RolCodigo.DOCENTE.value,
                Usuario.is_active == True,
            )
            .order_by(Usuario.apellidos, Usuario.nombres)
        )).all()
        ids_docentes = [f[0] for f in docentes]

        lec_por_docente = dict((await db.execute(
            select(ExamenLectura.docente_id, func.count(ExamenLectura.id))
            .where(ExamenLectura.docente_id.in_(ids_docentes or [-1]))
            .group_by(ExamenLectura.docente_id)
        )).all())
        mat_por_docente = dict((await db.execute(
            select(ExamenMatematica.docente_id, func.count(ExamenMatematica.id))
            .where(ExamenMatematica.docente_id.in_(ids_docentes or [-1]))
            .group_by(ExamenMatematica.docente_id)
        )).all())
        actividad = {
            f[0]: {"asignaciones": f[1], "completados": f[2], "estudiantes": f[3]}
            for f in (await db.execute(
                select(
                    AsignacionExamen.asignado_por_id,
                    func.count(func.distinct(AsignacionExamen.id)),
                    func.count(func.distinct(case(
                        (IntentoExamen.estado == "completado", IntentoExamen.asignacion_id),
                    ))),
                    func.count(func.distinct(IntentoExamen.estudiante_id)),
                )
                .select_from(AsignacionExamen)
                .outerjoin(
                    IntentoExamen,
                    IntentoExamen.asignacion_id == AsignacionExamen.id,
                )
                .where(AsignacionExamen.asignado_por_id.in_(ids_docentes or [-1]))
                .group_by(AsignacionExamen.asignado_por_id)
            )).all()
        }

        for id_, nombres, apellidos in docentes:
            act = actividad.get(id_, {})
            examenes = lec_por_docente.get(id_, 0) + mat_por_docente.get(id_, 0)
            cobertura_items.append(_item_cobertura(
                id_, _nombre_usuario(nombres, apellidos),
                detalle=None,
                examenes=examenes,
                estudiantes=act.get("estudiantes", 0),
                asignaciones=act.get("asignaciones", 0),
                completados=act.get("completados", 0),
            ))
        cobertura_items.sort(key=lambda x: (-(x["examenes"] or 0), -x["avance_pct"], x["nombre"]))

    elif es_docente:
        cobertura_titulo = "Avance por evaluación"
        cobertura_subtitulo = "Participación y rendimiento en las evaluaciones que asignaste."
        filas = (await db.execute(
            select(
                AsignacionExamen.id,
                AsignacionExamen.tipo_examen,
                AsignacionExamen.examen_id,
                AsignacionExamen.grado_id,
                AsignacionExamen.fecha_creacion,
            )
            .where(AsignacionExamen.asignado_por_id == docente_id)
            .order_by(AsignacionExamen.fecha_creacion.desc())
            .limit(24)
        )).all()
        ids_asig = [f[0] for f in filas]

        lec_ids = [f[2] for f in filas if f[1] == "lectura"]
        mat_ids = [f[2] for f in filas if f[1] == "matematica"]
        titulos_lectura = dict((await db.execute(
            select(ExamenLectura.id, ExamenLectura.titulo)
            .where(ExamenLectura.id.in_(lec_ids or [-1]))
        )).all())
        titulos_matematica = dict((await db.execute(
            select(ExamenMatematica.id, ExamenMatematica.titulo)
            .where(ExamenMatematica.id.in_(mat_ids or [-1]))
        )).all())
        grado_ids = [f[3] for f in filas if f[3]]
        grados = dict((await db.execute(
            select(Grado.id, Grado.nombre).where(Grado.id.in_(grado_ids or [-1]))
        )).all())

        stats = {
            f[0]: {
                "participantes": int(f[1] or 0),
                "completados": int(f[2] or 0),
                "nota": round(float(f[3]), 1) if f[3] is not None else None,
            }
            for f in (await db.execute(
                select(
                    IntentoExamen.asignacion_id,
                    func.count(func.distinct(IntentoExamen.estudiante_id)),
                    func.count(func.distinct(case(
                        (IntentoExamen.estado == "completado", IntentoExamen.estudiante_id),
                    ))),
                    func.avg(case(
                        (IntentoExamen.estado == "completado", IntentoExamen.nota_vigesimal),
                    )),
                )
                .where(IntentoExamen.asignacion_id.in_(ids_asig or [-1]))
                .group_by(IntentoExamen.asignacion_id)
            )).all()
        }

        for id_, tipo, examen_id, grado_id, _fecha in filas:
            titulo = (
                titulos_lectura.get(examen_id)
                if tipo == "lectura"
                else titulos_matematica.get(examen_id)
            ) or f"Evaluación de {'comunicación' if tipo == 'lectura' else 'matemática'}"
            stat = stats.get(id_, {})
            completados_asig = stat.get("completados", 0)
            participantes = stat.get("participantes", 0)
            cobertura_items.append(_item_cobertura(
                id_, titulo,
                detalle=grados.get(grado_id) if grado_id else None,
                area=tipo,
                participantes=participantes,
                asignaciones=participantes,
                completados=completados_asig,
                estudiantes=participantes,
                nota_promedio=stat.get("nota"),
            ))

    # ── Exámenes recientes ────────────────────────────────────────────────────
    limite_recientes = 6
    stmt_lec = select(ExamenLectura)
    if lec_filter is not True:
        stmt_lec = stmt_lec.where(lec_filter)
    stmt_lec = stmt_lec.order_by(ExamenLectura.fecha_creacion.desc()).limit(limite_recientes)

    stmt_mat = select(ExamenMatematica)
    if mat_filter is not True:
        stmt_mat = stmt_mat.where(mat_filter)
    stmt_mat = stmt_mat.order_by(ExamenMatematica.fecha_creacion.desc()).limit(limite_recientes)

    recientes = [
        {
            "id": e.id,
            "titulo": e.titulo or f"Examen {e.grado_nombre}",
            "grado": e.grado_nombre or "—",
            "area": "lectura",
            "fecha": iso_peru(e.fecha_creacion),
        }
        for e in (await db.execute(stmt_lec)).scalars().all()
    ] + [
        {
            "id": e.id,
            "titulo": e.titulo or f"Examen {e.grado_nombre}",
            "grado": e.grado_nombre or "—",
            "area": "matematica",
            "fecha": iso_peru(e.fecha_creacion),
        }
        for e in (await db.execute(stmt_mat)).scalars().all()
    ]
    recientes.sort(key=lambda x: x["fecha"] or "", reverse=True)

    return {
        "rol": rol.value,
        "alcance": alcance,
        "generado_en": iso_peru(ahora_peru()),
        "resumen": {
            "examenes": total_lectura + total_matematica,
            "examenes_lectura": total_lectura,
            "examenes_matematica": total_matematica,
            "asignaciones": total_asignaciones,
            "asignaciones_lectura": asig_lectura,
            "asignaciones_matematica": asig_matematica,
            "completados": completadas,
            "en_progreso": en_progreso,
            "sin_iniciar": sin_iniciar,
            "avance_pct": avance_pct,
            "estudiantes": total_estudiantes,
            "docentes": total_docentes,
            "instituciones": total_instituciones,
            "ugeles": total_ugeles,
        },
        "estados": {
            "completadas": completadas,
            "en_progreso": en_progreso,
            "sin_iniciar": sin_iniciar,
            "total": total_asignaciones,
        },
        "tendencia": tendencia,
        "cobertura": {
            "titulo": cobertura_titulo,
            "subtitulo": cobertura_subtitulo,
            "items": cobertura_items,
        },
        "areas": {
            "lectura": {"examenes": total_lectura, "asignaciones": asig_lectura},
            "matematica": {"examenes": total_matematica, "asignaciones": asig_matematica},
        },
        "recientes": recientes[:6],
    }
