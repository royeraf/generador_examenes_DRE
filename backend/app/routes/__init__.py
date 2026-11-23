"""
Router Central - Punto de entrada para todos los routers de la API.

Este módulo centraliza el registro de todos los routers de la aplicación,
facilitando la escalabilidad y mantenimiento del código.

Estructura de módulos:
- comunicacion/: Endpoints para el módulo LectoSistem (comprensión lectora)
- matematica/: Endpoints para el módulo MatSistem
- admin/: Endpoints de administración general
- shared/: Endpoints compartidos entre módulos
"""

from fastapi import APIRouter

# Asegurar que todos los modelos estén registrados en SQLAlchemy
import app.models.estudiante  # noqa: F401
import app.models.sesion  # noqa: F401

# Importar routers existentes (manteniendo compatibilidad)
from app.routes.preguntas import router as preguntas_router
from app.routes.lectosistem import router as lectosistem_router
from app.routes.admin import router as admin_router
from app.routes.matsistem import router as matsistem_router
from app.routes.auth import router as auth_router
from app.routes.examenes import router as examenes_router
from app.routes.ubigeo import router as ubigeo_router
from app.routes.organizacion import router as organizacion_router
from app.routes.registro import router as registro_router
from app.routes.estudiantes import router as estudiantes_router
from app.routes.metricas import router as metricas_router
from app.routes.gestion_estudiantes import router as gestion_estudiantes_router
from app.routes.monitoreo import router as monitoreo_router
from app.routes.escala import router as escala_router
from app.routes.realtime import router as realtime_router
from app.routes.reportes import router as reportes_router


def create_api_router() -> APIRouter:
    """
    Crea y configura el router principal de la API.
    
    Returns:
        APIRouter configurado con todos los sub-routers registrados.
    """
    api_router = APIRouter()
    
    # ==========================================================================
    # MÓDULO: COMUNICACIÓN (LectoSistem) - Comprensión Lectora
    # ==========================================================================
    api_router.include_router(
        preguntas_router,
        prefix="/preguntas",
        tags=["Preguntas - Comunicación"]
    )
    api_router.include_router(
        lectosistem_router,
        prefix="/lectosistem",
        tags=["LectoSistem - Comunicación"]
    )
    
    # ==========================================================================
    # MÓDULO: MATEMÁTICA (MatSistem)
    # ==========================================================================
    api_router.include_router(
        matsistem_router,
        prefix="/matsistem",
        tags=["MatSistem - Matemática"]
    )
    
    # ==========================================================================
    # MÓDULO: ADMINISTRACIÓN
    # ==========================================================================
    api_router.include_router(
        admin_router,
        prefix="/admin",
        tags=["Administración"]
    )

    # ==========================================================================
    # MÓDULO: AUTENTICACIÓN
    # ==========================================================================
    api_router.include_router(
        auth_router,
        prefix="/auth",
        tags=["Autenticación"]
    )

    # ==========================================================================
    # MÓDULO: EXÁMENES GUARDADOS
    # ==========================================================================
    api_router.include_router(
        examenes_router,
        prefix="/examenes",
        tags=["Exámenes Guardados"]
    )

    # ==========================================================================
    # MÓDULO: UBIGEO (Provincias y Distritos)
    # ==========================================================================
    api_router.include_router(
        ubigeo_router,
        prefix="/ubigeo",
        tags=["Ubigeo"]
    )

    # ==========================================================================
    # MÓDULO: ORGANIZACIÓN (UGELes e IEs)
    # ==========================================================================
    api_router.include_router(
        organizacion_router,
        prefix="/organizacion",
        tags=["Organización"]
    )

    # ==========================================================================
    # MÓDULO: REGISTRO Y CÓDIGOS DE CLASE
    # ==========================================================================
    api_router.include_router(
        registro_router,
        tags=["Registro"]
    )

    # ==========================================================================
    # MÓDULO: PORTAL ESTUDIANTIL
    # ==========================================================================
    api_router.include_router(
        estudiantes_router,
        tags=["Portal Estudiantil"]
    )

    # ==========================================================================
    # MÓDULO: MÉTRICAS SCOPED
    # ==========================================================================
    api_router.include_router(
        metricas_router,
        prefix="/metricas",
        tags=["Métricas"]
    )

    # ==========================================================================
    # MÓDULO: GESTIÓN DE ESTUDIANTES (Admin DRE/UGEL/Director)
    # ==========================================================================
    api_router.include_router(
        gestion_estudiantes_router,
        prefix="/gestion-estudiantes",
        tags=["Gestión de Estudiantes"]
    )

    # ==========================================================================
    # MÓDULO: MONITOREO DE SESIONES (solo especialistas DRE)
    # ==========================================================================
    api_router.include_router(
        monitoreo_router,
        prefix="/monitoreo",
        tags=["Monitoreo"]
    )

    # ==========================================================================
    # MÓDULO: ESCALA DE CALIFICACIÓN CNEB
    # ==========================================================================
    api_router.include_router(
        escala_router,
        tags=["Escala de Calificación"]
    )

    # ==========================================================================
    # MÓDULO: TIEMPO REAL (WebSocket)
    # ==========================================================================
    api_router.include_router(
        realtime_router,
        prefix="/realtime",
        tags=["Tiempo Real"]
    )

    # ==========================================================================
    # MÓDULO: REPORTES E INCIDENTES
    # ==========================================================================
    api_router.include_router(
        reportes_router,
        prefix="/reportes",
        tags=["Reportes e Incidentes"]
    )

    return api_router


# Router listo para usar
api_router = create_api_router()
