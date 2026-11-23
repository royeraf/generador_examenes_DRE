from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.core.tz import iso_peru

TipoReporte = Literal[
    "falla_tecnica", "problema_examen", "acceso_cuenta", "sugerencia", "otro"
]
SeveridadReporte = Literal["baja", "media", "alta"]
EstadoReporte = Literal["pendiente", "en_revision", "resuelto", "descartado"]


def _limpiar(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return None
    limpio = valor.strip()
    return limpio or None


class ReporteCreate(BaseModel):
    """Datos que envía el usuario desde el botón flotante de inicio."""

    tipo: TipoReporte
    severidad: SeveridadReporte = "media"
    asunto: str = Field(min_length=5, max_length=150)
    descripcion: str = Field(min_length=10, max_length=2000)
    contacto: Optional[str] = Field(default=None, max_length=200)
    ruta: Optional[str] = Field(default=None, max_length=300)
    navegador: Optional[str] = Field(default=None, max_length=400)

    @field_validator("asunto", "descripcion")
    @classmethod
    def _texto_obligatorio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El texto no puede estar vacío")
        return limpio

    @field_validator("contacto", "ruta", "navegador")
    @classmethod
    def _texto_opcional(cls, valor: Optional[str]) -> Optional[str]:
        return _limpiar(valor)


class ReporteUpdate(BaseModel):
    """Cambios que hace el equipo DRE al atender un reporte."""

    estado: Optional[EstadoReporte] = None
    respuesta: Optional[str] = Field(default=None, max_length=3000)

    @field_validator("respuesta")
    @classmethod
    def _respuesta(cls, valor: Optional[str]) -> Optional[str]:
        return _limpiar(valor)


class ReporteAdjuntoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre_original: str
    mime: str
    tamano: int
    fecha_creacion: datetime

    @field_serializer("fecha_creacion")
    def _fecha_en_hora_peru(self, valor: datetime) -> str:
        return iso_peru(valor)


class ReporteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tipo: str
    severidad: str
    asunto: str
    descripcion: str
    contacto: Optional[str] = None
    ruta: Optional[str] = None
    navegador: Optional[str] = None
    estado: str
    respuesta: Optional[str] = None
    atendido_por_nombre: Optional[str] = None
    fecha_atencion: Optional[datetime] = None
    reportante_nombre: Optional[str] = None
    reportante_identificador: Optional[str] = None
    reportante_rol: Optional[str] = None
    ie_nombre: Optional[str] = None
    ugel_nombre: Optional[str] = None
    adjuntos: List[ReporteAdjuntoOut] = Field(default_factory=list)
    fecha_creacion: datetime
    fecha_actualizacion: datetime

    @field_serializer("fecha_creacion", "fecha_actualizacion", "fecha_atencion")
    def _fechas_en_hora_peru(self, valor: Optional[datetime]) -> Optional[str]:
        return iso_peru(valor)


class ReporteResumen(BaseModel):
    total: int = 0
    pendientes: int = 0
    en_revision: int = 0
    resueltos: int = 0
    descartados: int = 0
    ultimas_24h: int = 0
