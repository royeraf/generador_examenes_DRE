"""Reportes e incidentes enviados por los usuarios de SIEVA.

El reportante puede ser staff (tabla ``usuarios``) o estudiante (tabla
``estudiantes``), por eso se guardan dos FKs opcionales y una copia
desnormalizada de su identidad. Así el equipo DRE conserva el contexto aunque
la cuenta se elimine o cambie de nombre.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base
from app.core.tz import ahora_peru


# Tipos de reporte aceptados por la API.
TIPOS_REPORTE = ("falla_tecnica", "problema_examen", "acceso_cuenta", "sugerencia", "otro")

# Niveles de impacto que ve el equipo que atiende los reportes.
SEVERIDADES_REPORTE = ("baja", "media", "alta")

# Flujo de atención.
ESTADOS_REPORTE = ("pendiente", "en_revision", "resuelto", "descartado")


class Reporte(Base):
    """Un reporte o incidente enviado desde la pantalla de inicio."""

    __tablename__ = "reportes_incidente"

    id = Column(Integer, primary_key=True, index=True)

    # Autor del reporte: exactamente uno de los dos (staff o estudiante).
    usuario_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    estudiante_id = Column(
        Integer, ForeignKey("estudiantes.id", ondelete="SET NULL"), nullable=True, index=True
    )

    tipo = Column(String(30), nullable=False, index=True)
    severidad = Column(String(20), nullable=False, default="media", index=True)
    asunto = Column(String(150), nullable=False)
    descripcion = Column(Text, nullable=False)

    # Datos de contacto opcionales para dar seguimiento al usuario.
    contacto = Column(String(200), nullable=True)

    # Contexto técnico capturado automáticamente por el frontend.
    ruta = Column(String(300), nullable=True)
    navegador = Column(String(400), nullable=True)

    # Atención del reporte.
    estado = Column(String(20), nullable=False, default="pendiente", index=True)
    respuesta = Column(Text, nullable=True)
    atendido_por_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True
    )
    atendido_por_nombre = Column(String(200), nullable=True)
    fecha_atencion = Column(DateTime(timezone=True), nullable=True)

    # Snapshot del reportante al momento del envío.
    reportante_nombre = Column(String(200), nullable=True)
    reportante_identificador = Column(String(20), nullable=True)
    reportante_rol = Column(String(50), nullable=True, index=True)
    ie_nombre = Column(String(200), nullable=True)
    ugel_nombre = Column(String(200), nullable=True)

    fecha_creacion = Column(
        DateTime(timezone=True),
        default=ahora_peru,
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    fecha_actualizacion = Column(
        DateTime(timezone=True),
        default=ahora_peru,
        onupdate=ahora_peru,
        nullable=False,
    )

    adjuntos = relationship(
        "ReporteAdjunto",
        back_populates="reporte",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="ReporteAdjunto.id",
    )

    __table_args__ = (
        Index("ix_reportes_estado_fecha", "estado", "fecha_creacion"),
    )

    def __repr__(self) -> str:
        return f"<Reporte {self.id} {self.tipo} {self.estado}>"


class ReporteAdjunto(Base):
    """Archivo adjunto (captura o PDF) de un reporte."""

    __tablename__ = "reportes_adjuntos"

    id = Column(Integer, primary_key=True, index=True)
    reporte_id = Column(
        Integer, ForeignKey("reportes_incidente.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    nombre_original = Column(String(255), nullable=False)
    nombre_guardado = Column(String(255), nullable=False, unique=True)
    mime = Column(String(100), nullable=False)
    tamano = Column(Integer, nullable=False)
    fecha_creacion = Column(
        DateTime(timezone=True),
        default=ahora_peru,
        server_default=func.now(),
        nullable=False,
    )

    reporte = relationship("Reporte", back_populates="adjuntos")

    def __repr__(self) -> str:
        return f"<ReporteAdjunto {self.id} {self.nombre_original}>"
