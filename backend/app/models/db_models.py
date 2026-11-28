from sqlalchemy import Column, Integer, String, Text, ForeignKey, Enum, DateTime, JSON, Boolean, Float, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.core.database import Base
from app.core.tz import ahora_peru


# =============================================================================
# ENUMS
# =============================================================================

class NivelEducativo(str, enum.Enum):
    """Nivel educativo enum."""
    INICIAL = "inicial"
    PRIMARIA = "primaria"
    SECUNDARIA = "secundaria"


class TipoCapacidad(str, enum.Enum):
    """Tipo de capacidad para comprensión lectora."""
    LITERAL = "literal"
    INFERENCIAL = "inferencial"
    CRITICO = "critico"


class AreaCurricular(str, enum.Enum):
    """Área curricular del sistema."""
    COMUNICACION = "comunicacion"
    MATEMATICA = "matematica"


# =============================================================================
# ORGANIZACIÓN: ROLES, UGELES, INSTITUCIONES EDUCATIVAS
# =============================================================================

class Rol(Base):
    """Roles del sistema. Tabla semilla con 7 registros fijos."""
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(50), unique=True, nullable=False, index=True)
    nombre = Column(String(100), nullable=False)
    descripcion = Column(Text, nullable=True)
    nivel = Column(Integer, nullable=False)  # 1=DRE, 2=UGEL, 3=IE, 4=Auxiliar, 5=Docente, 6=Estudiante
    orden = Column(Integer, nullable=False)
    # Módulos habilitados por defecto para este rol (NULL = usar hardcoded en enums.py)
    modulos_default = Column(JSON, nullable=True)

    def __repr__(self):
        return f"<Rol {self.codigo}>"


class Ugel(Base):
    """Unidades de Gestión Educativa Local."""
    __tablename__ = "ugeles"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(20), unique=True, nullable=False)
    nombre = Column(String(200), nullable=False)
    provincia_id = Column(Integer, ForeignKey("provincias.id", ondelete="SET NULL"), nullable=True)
    is_active = Column(Boolean, default=True)
    fecha_creacion = Column(DateTime(timezone=True), default=ahora_peru, server_default=func.now())

    provincia = relationship("Provincia", lazy="joined")
    instituciones = relationship("InstitucionEducativa", back_populates="ugel")

    @property
    def provincia_nombre(self):
        return self.provincia.nombre if self.provincia else None

    def __repr__(self):
        return f"<Ugel {self.nombre}>"


class InstitucionEducativa(Base):
    """Instituciones Educativas dentro de una UGEL."""
    __tablename__ = "instituciones_educativas"

    id = Column(Integer, primary_key=True, index=True)
    codigo_modular = Column(String(20), unique=True, nullable=False)
    nombre = Column(String(300), nullable=False)
    direccion = Column(Text, nullable=True)
    ugel_id = Column(Integer, ForeignKey("ugeles.id"), nullable=False)
    distrito_id = Column(Integer, ForeignKey("distritos.id", ondelete="SET NULL"), nullable=True)
    is_active = Column(Boolean, default=True)
    fecha_creacion = Column(DateTime(timezone=True), default=ahora_peru, server_default=func.now())

    ugel = relationship("Ugel", back_populates="instituciones")
    distrito = relationship("Distrito", lazy="joined")
    niveles = relationship("InstitucionNivel", cascade="all, delete-orphan", lazy="selectin")

    @property
    def distrito_nombre(self):
        return self.distrito.nombre if self.distrito else None

    @property
    def nivel_educativo(self) -> list:
        return [n.nivel for n in self.niveles]

    def __repr__(self):
        return f"<IE {self.nombre}>"


class InstitucionNivel(Base):
    """Nivel educativo de una institución (normaliza el antiguo nivel_educativo JSON)."""
    __tablename__ = "institucion_niveles"

    id = Column(Integer, primary_key=True, index=True)
    institucion_id = Column(Integer, ForeignKey("instituciones_educativas.id", ondelete="CASCADE"), nullable=False)
    nivel = Column(String(20), nullable=False)

    __table_args__ = (
        UniqueConstraint("institucion_id", "nivel", name="uq_institucion_nivel"),
    )

    def __repr__(self):
        return f"<InstitucionNivel ie={self.institucion_id} nivel={self.nivel}>"


class Matricula(Base):
    """Inscripción de un estudiante en un grado/sección/año escolar. Una fila por año."""
    __tablename__ = "matriculas"

    id = Column(Integer, primary_key=True, index=True)
    estudiante_id = Column(Integer, ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False)
    año_escolar = Column(Integer, nullable=False)
    grado_id = Column(Integer, ForeignKey("grados.id"), nullable=False)
    seccion = Column(String(10), nullable=False)
    institucion_educativa_id = Column(Integer, ForeignKey("instituciones_educativas.id"), nullable=False)
    ugel_id = Column(Integer, ForeignKey("ugeles.id", ondelete="SET NULL"), nullable=True)
    is_active = Column(Boolean, default=True)
    fecha_creacion = Column(DateTime(timezone=True), default=ahora_peru, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("estudiante_id", "año_escolar", name="uq_matricula_estudiante_anio"),
    )

    grado = relationship("Grado")
    institucion_educativa = relationship("InstitucionEducativa")

    def __repr__(self):
        return f"<Matricula estudiante={self.estudiante_id} {self.año_escolar} grado={self.grado_id} {self.seccion}>"


class CodigoClase(Base):
    """Códigos generados por docentes/directores para auto-registro de estudiantes."""
    __tablename__ = "codigos_clase"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(10), unique=True, nullable=False, index=True)
    creado_por_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    institucion_educativa_id = Column(Integer, ForeignKey("instituciones_educativas.id"), nullable=False)
    grado_id = Column(Integer, ForeignKey("grados.id"), nullable=False)
    seccion = Column(String(10), nullable=False)
    año_escolar = Column(Integer, nullable=False, default=lambda: __import__('datetime').datetime.now().year)
    max_estudiantes = Column(Integer, default=40)
    is_active = Column(Boolean, default=True)
    fecha_creacion = Column(DateTime(timezone=True), default=ahora_peru, server_default=func.now())
    fecha_expiracion = Column(DateTime(timezone=True), nullable=True)

    creado_por = relationship("Usuario", foreign_keys=[creado_por_id])
    institucion_educativa = relationship("InstitucionEducativa")
    grado = relationship("Grado")

    __table_args__ = (
        UniqueConstraint("institucion_educativa_id", "grado_id", "seccion", "año_escolar", name="uq_aula_ie_grado_seccion_anio"),
    )

    def __repr__(self):
        return f"<CodigoClase {self.codigo} grado={self.grado_id} seccion={self.seccion}>"


# =============================================================================
# MODELOS COMPARTIDOS
# =============================================================================

class Grado(Base):
    """Modelo para grados escolares (compartido entre áreas)."""
    __tablename__ = "grados"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    numero = Column(Integer, nullable=False)
    nivel = Column(String(20), nullable=False)
    orden = Column(Integer, nullable=False)

    # Relationships - Comunicación
    desempenos = relationship("Desempeno", back_populates="grado")

    # Relationships - Matemática
    estandares_mat = relationship("EstandarMatematica", back_populates="grado")
    desempenos_mat = relationship("DesempenoMatematica", back_populates="grado")

    def __repr__(self):
        return f"<Grado {self.nombre}>"


# =============================================================================
# MODELOS DE COMUNICACIÓN (Comprensión Lectora) - LectoSistem
# =============================================================================

class Capacidad(Base):
    """Modelo para capacidades de comprensión lectora."""
    __tablename__ = "capacidades"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(200), nullable=False)
    tipo = Column(String(20), nullable=False)
    descripcion = Column(Text, nullable=True)

    desempenos = relationship("Desempeno", back_populates="capacidad")

    def __repr__(self):
        return f"<Capacidad {self.tipo}: {self.nombre[:50]}>"


class Desempeno(Base):
    """Modelo para desempeños precisados de comprensión lectora."""
    __tablename__ = "desempenos"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(10), nullable=False)
    descripcion = Column(Text, nullable=False)

    grado_id = Column(Integer, ForeignKey("grados.id"), nullable=False)
    capacidad_id = Column(Integer, ForeignKey("capacidades.id"), nullable=False)

    grado = relationship("Grado", back_populates="desempenos")
    capacidad = relationship("Capacidad", back_populates="desempenos")

    def __repr__(self):
        return f"<Desempeno {self.codigo}: {self.descripcion[:50]}>"


# =============================================================================
# MODELOS DE MATEMÁTICA - MatSistem
# =============================================================================

class CompetenciaMatematica(Base):
    """Las 4 competencias matemáticas según MINEDU."""
    __tablename__ = "competencias_matematica"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(Integer, nullable=False, unique=True)
    nombre = Column(String(200), nullable=False)
    descripcion = Column(Text, nullable=True)

    capacidades = relationship("CapacidadMatematica", back_populates="competencia")
    estandares = relationship("EstandarMatematica", back_populates="competencia")

    def __repr__(self):
        return f"<CompetenciaMat {self.codigo}: {self.nombre[:50]}>"


class CapacidadMatematica(Base):
    """Capacidades de matemática (4 por competencia)."""
    __tablename__ = "capacidades_matematica"

    id = Column(Integer, primary_key=True, index=True)
    orden = Column(Integer, nullable=False)
    nombre = Column(String(300), nullable=False)
    descripcion = Column(Text, nullable=True)

    competencia_id = Column(Integer, ForeignKey("competencias_matematica.id"), nullable=False)

    competencia = relationship("CompetenciaMatematica", back_populates="capacidades")
    desempenos = relationship("DesempenoMatematica", back_populates="capacidad")

    def __repr__(self):
        return f"<CapacidadMat {self.orden}: {self.nombre[:50]}>"


class EstandarMatematica(Base):
    """Estándares de aprendizaje de matemática por ciclo."""
    __tablename__ = "estandares_matematica"

    id = Column(Integer, primary_key=True, index=True)
    descripcion = Column(Text, nullable=False)
    ciclo = Column(String(20), nullable=True)

    grado_id = Column(Integer, ForeignKey("grados.id"), nullable=False)
    competencia_id = Column(Integer, ForeignKey("competencias_matematica.id"), nullable=False)

    grado = relationship("Grado", back_populates="estandares_mat")
    competencia = relationship("CompetenciaMatematica", back_populates="estandares")

    def __repr__(self):
        return f"<EstandarMat grado={self.grado_id} comp={self.competencia_id}>"


class DesempenoMatematica(Base):
    """Desempeños de matemática por grado y capacidad."""
    __tablename__ = "desempenos_matematica"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(10), nullable=False)
    descripcion = Column(Text, nullable=False)

    grado_id = Column(Integer, ForeignKey("grados.id"), nullable=False)
    capacidad_id = Column(Integer, ForeignKey("capacidades_matematica.id"), nullable=False)

    grado = relationship("Grado", back_populates="desempenos_mat")
    capacidad = relationship("CapacidadMatematica", back_populates="desempenos")

    def __repr__(self):
        return f"<DesempenoMat {self.codigo}: {self.descripcion[:50]}>"


# =============================================================================
# MODELOS DE EXÁMENES GENERADOS
# =============================================================================

class ExamenLectura(Base):
    """Exámenes de comprensión lectora generados por docentes."""
    __tablename__ = "examenes_lectura"

    id = Column(Integer, primary_key=True, index=True)
    # FK a usuarios (antes docentes) — columna renombrada para compatibilidad
    docente_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    grado_id = Column(Integer, ForeignKey("grados.id"), nullable=True)
    fecha_creacion = Column(DateTime(timezone=True), default=ahora_peru, server_default=func.now(), nullable=False)

    titulo = Column(String(300), nullable=True)
    grado_nombre = Column(String(100), nullable=True)
    nivel_dificultad = Column(String(50), nullable=True)
    modelo_ia = Column(String(50), nullable=True)
    # Origen de la lectura generada con IA (tema, autor y fuente).
    tema = Column(String(300), nullable=True)
    autor = Column(String(200), nullable=True)
    fuente = Column(String(300), nullable=True)

    saludo = Column(Text, nullable=True)
    instrucciones = Column(Text, nullable=True)
    desempenos_usados = Column(Text, nullable=True)

    usuario = relationship("Usuario", back_populates="examenes_lectura", foreign_keys=[docente_id])
    grado = relationship("Grado")
    textos = relationship(
        "TextoExamen",
        back_populates="examen_lectura",
        cascade="all, delete-orphan",
        foreign_keys="TextoExamen.examen_lectura_id",
    )
    preguntas_rel = relationship(
        "PreguntaExamen",
        back_populates="examen_lectura",
        cascade="all, delete-orphan",
        foreign_keys="PreguntaExamen.examen_lectura_id",
    )

    def __repr__(self):
        return f"<ExamenLectura id={self.id} docente={self.docente_id} grado={self.grado_nombre}>"


class ExamenMatematica(Base):
    """Exámenes de matemática generados por docentes."""
    __tablename__ = "examenes_matematica"

    id = Column(Integer, primary_key=True, index=True)
    docente_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    grado_id = Column(Integer, ForeignKey("grados.id"), nullable=True)
    competencia_id = Column(Integer, ForeignKey("competencias_matematica.id"), nullable=True)
    fecha_creacion = Column(DateTime(timezone=True), default=ahora_peru, server_default=func.now(), nullable=False)

    titulo = Column(String(300), nullable=True)
    grado_nombre = Column(String(100), nullable=True)
    nivel_dificultad = Column(String(50), nullable=True)
    modelo_ia = Column(String(50), nullable=True)

    saludo = Column(Text, nullable=True)
    instrucciones = Column(Text, nullable=True)
    tipo_producto = Column(Integer, nullable=True)
    # Documento completo para el tipo 5 (actividad INICIO/DESARROLLO/CIERRE).
    # Solo se usa como snapshot; las preguntas/lecturas operativas viven normalizadas.
    contenido_json = Column(JSON, nullable=True)
    desempenos_usados = Column(Text, nullable=True)

    usuario = relationship("Usuario", back_populates="examenes_matematica", foreign_keys=[docente_id])
    grado = relationship("Grado")
    competencia = relationship("CompetenciaMatematica")
    textos = relationship(
        "TextoExamen",
        back_populates="examen_matematica",
        cascade="all, delete-orphan",
        foreign_keys="TextoExamen.examen_matematica_id",
    )
    preguntas_rel = relationship(
        "PreguntaExamen",
        back_populates="examen_matematica",
        cascade="all, delete-orphan",
        foreign_keys="PreguntaExamen.examen_matematica_id",
    )

    def __repr__(self):
        return f"<ExamenMatematica id={self.id} docente={self.docente_id} grado={self.grado_nombre}>"


# =============================================================================
# FASE 3: SISTEMA DE EXÁMENES PARA ESTUDIANTES
# =============================================================================

class AsignacionExamen(Base):
    """Asignación de un examen generado a un grado/sección por un docente."""
    __tablename__ = "asignaciones_examen"

    id = Column(Integer, primary_key=True, index=True)
    tipo_examen = Column(String(20), nullable=False)  # "lectura" | "matematica"
    examen_id = Column(Integer, nullable=False)        # FK lógica a examenes_lectura.id o examenes_matematica.id según tipo_examen
    asignado_por_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    institucion_educativa_id = Column(Integer, ForeignKey("instituciones_educativas.id"), nullable=True)
    codigo_clase_id = Column(Integer, ForeignKey("codigos_clase.id", ondelete="SET NULL"), nullable=True)
    grado_id = Column(Integer, ForeignKey("grados.id"), nullable=True)
    seccion = Column(String(10), nullable=True)  # None = todas las secciones
    año_escolar = Column(Integer, nullable=True, default=lambda: __import__('datetime').datetime.now().year)

    fecha_inicio = Column(DateTime(timezone=True), nullable=True)
    fecha_fin = Column(DateTime(timezone=True), nullable=True)
    duracion_minutos = Column(Integer, nullable=True)
    intentos_permitidos = Column(Integer, default=1)
    mostrar_resultados = Column(Boolean, default=True)
    mezclar_preguntas = Column(Boolean, default=False, nullable=False)
    mezclar_alternativas = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True)
    fecha_creacion = Column(DateTime(timezone=True), default=ahora_peru, server_default=func.now())

    __table_args__ = (
        CheckConstraint("tipo_examen IN ('lectura', 'matematica')", name="ck_asignacion_tipo_examen"),
    )

    asignado_por = relationship("Usuario", foreign_keys=[asignado_por_id])
    institucion_educativa = relationship("InstitucionEducativa")
    codigo_clase = relationship("CodigoClase")
    grado = relationship("Grado")
    intentos = relationship("IntentoExamen", back_populates="asignacion", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<AsignacionExamen id={self.id} tipo={self.tipo_examen}>"


class IntentoExamen(Base):
    """Registro de un intento de un estudiante en un examen asignado."""
    __tablename__ = "intentos_examen"

    id = Column(Integer, primary_key=True, index=True)
    asignacion_id = Column(Integer, ForeignKey("asignaciones_examen.id"), nullable=False)
    estudiante_id = Column(Integer, ForeignKey("estudiantes.id"), nullable=False)

    numero_intento = Column(Integer, nullable=False, default=1)
    estado = Column(String(20), nullable=False, default="pendiente")  # EstadoIntento enum values

    fecha_inicio = Column(DateTime(timezone=True), nullable=True)
    fecha_fin = Column(DateTime(timezone=True), nullable=True)

    puntaje_total = Column(Float, nullable=True)  # 0-100, cache de RespuestaIntento
    preguntas_correctas = Column(Integer, nullable=True)
    preguntas_total = Column(Integer, nullable=True)
    nivel_logro = Column(String(50), nullable=True)  # NivelLogro enum values
    nota_vigesimal = Column(Float, nullable=True)    # 0-20, escala CNEB (derivada de puntaje_total)
    nivel_cneb = Column(String(2), nullable=True)    # "AD" | "A" | "B" | "C"

    fecha_creacion = Column(DateTime(timezone=True), default=ahora_peru, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("asignacion_id", "estudiante_id", "numero_intento", name="uq_intento"),
    )

    asignacion = relationship("AsignacionExamen", back_populates="intentos")
    estudiante = relationship("Estudiante", foreign_keys=[estudiante_id])

    def __repr__(self):
        return f"<IntentoExamen id={self.id} estudiante={self.estudiante_id} estado={self.estado}>"


class ProgresoEstudiante(Base):
    """Tabla agregada de progreso por estudiante y área curricular."""
    __tablename__ = "progreso_estudiante"

    id = Column(Integer, primary_key=True, index=True)
    matricula_id = Column(Integer, ForeignKey("matriculas.id", ondelete="CASCADE"), nullable=False)
    area = Column(String(20), nullable=False)  # "comunicacion" o "matematica"

    total_examenes_completados = Column(Integer, default=0)
    puntaje_promedio = Column(Float, nullable=True)
    nivel_logro_actual = Column(String(50), nullable=True)
    dominio_desempenos = Column(JSON, nullable=True)
    ultima_actividad = Column(DateTime(timezone=True), nullable=True)
    fecha_creacion = Column(DateTime(timezone=True), default=ahora_peru, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("matricula_id", "area", name="uq_progreso_matricula_area"),
    )

    matricula = relationship("Matricula")

    def __repr__(self):
        return f"<ProgresoEstudiante matricula={self.matricula_id} area={self.area}>"


# =============================================================================
# NORMALIZACIÓN: PREGUNTAS Y RESPUESTAS
# =============================================================================

class PreguntaExamen(Base):
    """Pregunta individual de un examen (lectura o matemática).
    Fuente única de verdad: reemplaza los JSON 'preguntas' y 'tabla_respuestas'."""
    __tablename__ = "preguntas_examen"

    id = Column(Integer, primary_key=True, index=True)
    # FK lógica al examen — exactamente una debe ser no nula
    examen_lectura_id = Column(Integer, ForeignKey("examenes_lectura.id", ondelete="CASCADE"), nullable=True)
    examen_matematica_id = Column(Integer, ForeignKey("examenes_matematica.id", ondelete="CASCADE"), nullable=True)

    numero = Column(Integer, nullable=False)
    tipo = Column(String(20), nullable=False, default="cerrada", server_default="cerrada")
    enunciado = Column(Text, nullable=False)
    contexto = Column(Text, nullable=True)
    opcion_a = Column(Text, nullable=True)
    opcion_b = Column(Text, nullable=True)
    opcion_c = Column(Text, nullable=True)
    opcion_d = Column(Text, nullable=True)
    opcion_e = Column(Text, nullable=True)
    respuesta_correcta = Column(String(1), nullable=True)      # A | B | C | D | E (NULL en abiertas)
    respuesta_esperada = Column(Text, nullable=True)           # abiertas
    espacio_respuesta = Column(Text, nullable=True)            # abiertas
    nivel = Column(String(20), nullable=True)                  # literal | inferencial | critico
    desempeno_codigo = Column(String(50), nullable=True)
    desempeno_descripcion = Column(Text, nullable=True)
    criterio_evaluacion = Column(Text, nullable=True)
    justificacion = Column(Text, nullable=True)
    retroalimentacion_correcta = Column(Text, nullable=True)   # pre-generada: si el estudiante acierta
    retroalimentacion_incorrecta = Column(Text, nullable=True) # pre-generada: si el estudiante falla

    __table_args__ = (
        CheckConstraint(
            "(examen_lectura_id IS NOT NULL AND examen_matematica_id IS NULL) OR "
            "(examen_lectura_id IS NULL AND examen_matematica_id IS NOT NULL)",
            name="ck_pregunta_exactamente_un_examen",
        ),
        UniqueConstraint("examen_lectura_id", "numero", name="uq_pregunta_lectura_numero"),
        UniqueConstraint("examen_matematica_id", "numero", name="uq_pregunta_matematica_numero"),
    )

    examen_lectura = relationship(
        "ExamenLectura", back_populates="preguntas_rel", foreign_keys=[examen_lectura_id]
    )
    examen_matematica = relationship(
        "ExamenMatematica", back_populates="preguntas_rel", foreign_keys=[examen_matematica_id]
    )
    # Las respuestas se borran en bloque antes de eliminar el examen
    # (ver routes/examenes.py) para no depender del cascade de MyISAM.
    respuestas = relationship(
        "RespuestaIntento",
        back_populates="pregunta",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self):
        return f"<PreguntaExamen #{self.numero} lec={self.examen_lectura_id} mat={self.examen_matematica_id}>"


class TextoExamen(Base):
    """Texto de lectura o situación problemática de un examen.

    Fuente única de verdad desde Release B. Las columnas legacy
    `examenes_lectura.lectura`/`lecturas` y
    `examenes_matematica.situacion_problematica` fueron eliminadas.
    Un examen puede tener 1..N textos.
    """
    __tablename__ = "textos_examen"

    id = Column(Integer, primary_key=True, index=True)
    examen_lectura_id = Column(Integer, ForeignKey("examenes_lectura.id", ondelete="CASCADE"), nullable=True)
    examen_matematica_id = Column(Integer, ForeignKey("examenes_matematica.id", ondelete="CASCADE"), nullable=True)
    orden = Column(Integer, nullable=False)
    titulo = Column(String(300), nullable=True)
    texto = Column(Text, nullable=False)
    # Origen de la lectura cuando el docente sube sus propios textos.
    autor = Column(String(200), nullable=True)
    fuente = Column(String(300), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "(examen_lectura_id IS NOT NULL AND examen_matematica_id IS NULL) OR "
            "(examen_lectura_id IS NULL AND examen_matematica_id IS NOT NULL)",
            name="ck_texto_exactamente_un_examen",
        ),
        UniqueConstraint("examen_lectura_id", "orden", name="uq_texto_lectura_orden"),
        UniqueConstraint("examen_matematica_id", "orden", name="uq_texto_matematica_orden"),
    )

    examen_lectura = relationship(
        "ExamenLectura", back_populates="textos", foreign_keys=[examen_lectura_id]
    )
    examen_matematica = relationship(
        "ExamenMatematica", back_populates="textos", foreign_keys=[examen_matematica_id]
    )

    def __repr__(self):
        return f"<TextoExamen orden={self.orden} lec={self.examen_lectura_id} mat={self.examen_matematica_id}>"


class RespuestaIntento(Base):
    """Respuesta individual de un estudiante en un intento de examen.
    Reemplaza el JSON 'respuestas' en IntentoExamen."""
    __tablename__ = "respuestas_intento"

    id = Column(Integer, primary_key=True, index=True)
    intento_id = Column(Integer, ForeignKey("intentos_examen.id", ondelete="CASCADE"), nullable=False)
    pregunta_id = Column(Integer, ForeignKey("preguntas_examen.id", ondelete="CASCADE"), nullable=False)
    respuesta_dada = Column(Text, nullable=False)        # A-E en cerradas; texto libre en abiertas
    es_correcta = Column(Boolean, nullable=False)
    retroalimentacion_ia = Column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("intento_id", "pregunta_id", name="uq_respuesta_intento"),
    )

    intento = relationship("IntentoExamen", foreign_keys=[intento_id])
    pregunta = relationship("PreguntaExamen", back_populates="respuestas")

    def __repr__(self):
        return f"<RespuestaIntento intento={self.intento_id} pregunta={self.pregunta_id} ok={self.es_correcta}>"
