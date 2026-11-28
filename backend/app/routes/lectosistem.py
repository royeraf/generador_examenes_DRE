from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from pydantic import BaseModel, Field
import time

from app.core.database import get_db
from app.models.db_models import Grado, Capacidad, Desempeno, ExamenLectura
from app.models.usuario import Usuario
from app.services.lectosistem_service import lectosistem_service
from app.services.file_service import file_extraction_service
from app.services.word_generator import generar_examen_word
from app.api.dependencies import require_modulo

router = APIRouter()


# Schemas
class GradoResponse(BaseModel):
    id: int
    nombre: str
    numero: int
    nivel: str
    
    class Config:
        from_attributes = True


class CapacidadResponse(BaseModel):
    id: int
    nombre: str
    tipo: str
    
    class Config:
        from_attributes = True


class DesempenoResponse(BaseModel):
    id: int
    codigo: str
    descripcion: str
    capacidad_tipo: Optional[str] = None
    
    class Config:
        from_attributes = True


class GenerarPreguntasRequest(BaseModel):
    grado_id: int = Field(..., description="ID del grado escolar")
    nivel_logro: str = Field(
        default="en_proceso", 
        description="Nivel de logro: pre_inicio, inicio, en_proceso, logro_esperado, logro_destacado"
    )
    nivel_dificultad: str = Field(
        default="intermedio",
        description="Nivel de dificultad: basico (simple, sencillo), intermedio (demanda cognitiva media), avanzado (complejo, alta demanda cognitiva)"
    )
    cantidad: int = Field(default=3, ge=1, le=20, description="Cantidad de preguntas a generar")
    texto_base: Optional[str] = Field(None, description="Texto de lectura único (retrocompatibilidad)")
    textos_base: Optional[list[dict]] = Field(None, description="Lista de textos: [{titulo, texto}]")
    desempeno_ids: Optional[list[int]] = Field(None, description="IDs de desempeños seleccionados")
    modelo: Optional[str] = Field("gemini", description="Modelo de IA a usar: gemini o chatgpt")
    tipo_textual: Optional[str] = Field(None, description="Tipo textual: narrativo, descriptivo, instructivo, argumentativo, expositivo")
    formato_textual: Optional[str] = Field(None, description="Formato textual: continuo, discontinuo, mixto, multiple")
    tema: Optional[str] = Field(None, max_length=300, description="Tema que abordará la lectura generada por IA")
    cantidad_literal: Optional[int] = Field(None, ge=0, description="Cantidad de preguntas literales")
    cantidad_inferencial: Optional[int] = Field(None, ge=0, description="Cantidad de preguntas inferenciales")
    cantidad_critico: Optional[int] = Field(None, ge=0, description="Cantidad de preguntas críticas")



# Endpoints
@router.get("/grados", response_model=list[GradoResponse])
async def listar_grados(db: AsyncSession = Depends(get_db)):
    """Lista todos los grados escolares disponibles."""
    grados = await lectosistem_service.get_grados(db)
    return grados


@router.get("/grados/{grado_id}/desempenos")
async def listar_desempenos_por_grado(
    grado_id: int,
    tipo_capacidad: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Lista los desempeños de un grado específico.
    
    - **grado_id**: ID del grado
    - **tipo_capacidad**: Filtrar por tipo (literal, inferencial, critico)
    """
    if tipo_capacidad:
        desempenos = await lectosistem_service.get_desempenos_por_capacidad(db, grado_id, tipo_capacidad)
    else:
        desempenos = await lectosistem_service.get_desempenos_por_grado(db, grado_id)
    
    return [
        {
            "id": d.id,
            "codigo": d.codigo,
            "descripcion": d.descripcion,
            "capacidad_tipo": d.capacidad.tipo if d.capacidad else None,
            "capacidad_nombre": d.capacidad.nombre if d.capacidad else None
        }
        for d in desempenos
    ]


@router.get("/niveles-logro")
async def listar_niveles_logro():
    """Lista los niveles de logro disponibles y su descripción."""
    return {
        "niveles": [
            {
                "id": "pre_inicio",
                "nombre": "Pre Inicio",
                "descripcion": "Desempeños del grado inferior (20%)",
                "recomendacion": "Estudiantes que aún no alcanzan los aprendizajes mínimos"
            },
            {
                "id": "inicio",
                "nombre": "Inicio",
                "descripcion": "Desempeños LITERALES del grado actual (20%)",
                "recomendacion": "Preguntas de nivel literal/explícito"
            },
            {
                "id": "en_proceso",
                "nombre": "En Proceso",
                "descripcion": "Desempeños INFERENCIALES del grado actual (20%)",
                "recomendacion": "Preguntas que requieren inferencia"
            },
            {
                "id": "logro_esperado",
                "nombre": "Logro Esperado",
                "descripcion": "Desempeños CRÍTICOS del grado actual (20%)",
                "recomendacion": "Preguntas de reflexión y evaluación crítica"
            },
            {
                "id": "logro_destacado",
                "nombre": "Logro Destacado",
                "descripcion": "Desempeños del grado superior (20%)",
                "recomendacion": "Desafíos para estudiantes avanzados"
            }
        ]
    }


@router.post("/generar")
async def generar_preguntas_lectura(
    request: GenerarPreguntasRequest,
    req: Request,
    db: AsyncSession = Depends(get_db),
    _: Usuario = Depends(require_modulo("lectosistem"))
):
    """
    Genera preguntas de comprensión lectora basadas en desempeños seleccionados.
    Si el request incluye un token JWT válido, el exámen se guarda automáticamente.
    """
    try:
        # Normalizar: si llega texto_base (legacy) convertir a textos_base
        textos_base = request.textos_base
        if not textos_base and request.texto_base:
            textos_base = [{"titulo": "", "texto": request.texto_base}]

        result = await lectosistem_service.generar_preguntas_por_desempenos(
            db=db,
            grado_id=request.grado_id,
            desempeno_ids=request.desempeno_ids or [],
            cantidad=request.cantidad,
            textos_base=textos_base,
            modelo=request.modelo,
            nivel_dificultad=request.nivel_dificultad,
            tipo_textual=request.tipo_textual,
            formato_textual=request.formato_textual,
            tema=request.tema,
            cantidad_literal=request.cantidad_literal,
            cantidad_inferencial=request.cantidad_inferencial,
            cantidad_critico=request.cantidad_critico
        )

        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")


@router.get("/capacidades")
async def listar_capacidades(db: AsyncSession = Depends(get_db)):
    """Lista todas las capacidades disponibles."""
    from sqlalchemy import select
    result = await db.execute(select(Capacidad))
    capacidades = result.scalars().all()
    
    return [
        {
            "id": c.id,
            "nombre": c.nombre,
            "tipo": c.tipo,
            "descripcion": c.descripcion
        }
        for c in capacidades
    ]


@router.get("/ocr-status")
async def ocr_status():
    """
    Diagnóstico del OCR para PDFs escaneados.

    Devuelve si Tesseract está disponible en el servidor y qué idiomas
    tiene instalados. Útil para verificar el entorno sin subir archivos.
    """
    return await run_in_threadpool(file_extraction_service.tesseract_info)


@router.post("/upload-texto")
async def upload_texto_base(files: list[UploadFile] = File(...)):
    """
    Sube uno o más archivos PDF o Word y extrae el texto para usarlo como base de preguntas.

    Validaciones de seguridad aplicadas:
    - Máximo 5 archivos por petición
    - Extensiones permitidas: .pdf, .docx, .doc
    - Tamaño máximo por archivo: 10 MB
    - Verificación de firma real del archivo (magic bytes)
    - Detección de JavaScript, macros y scripts maliciosos
    - OCR automático (Tesseract spa+eng) para PDFs escaneados sin texto
      (presupuesto de 40s por petición, con páginas escaneadas en paralelo;
      la metadata indica `ocr_aplicado`, `ocr_paginas` y `ocr_paginas_omitidas`)

    Returns:
        - texto: Texto combinado extraído de todos los archivos
        - archivos: Lista con metadata de cada archivo procesado
        - total_palabras: Total de palabras en todos los archivos
    """
    MAX_FILES = 5
    if len(files) > MAX_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"Se permiten máximo {MAX_FILES} archivos por petición. Se recibieron {len(files)}."
        )

    if len(files) == 0:
        raise HTTPException(status_code=400, detail="Debe enviar al menos un archivo.")

    # Presupuesto total de OCR para TODA la petición: evita que nginx (504) o
    # gunicorn corten la conexión antes de que el backend pueda responder.
    deadline = time.monotonic() + file_extraction_service.OCR_TIME_BUDGET_SECONDS

    textos = []
    archivos_metadata = []
    errores = []
    total_palabras = 0
    total_caracteres = 0

    for file in files:
        try:
            text, metadata = await file_extraction_service.extract_text_from_file(
                file, deadline=deadline
            )
            textos.append(f"=== {metadata['filename']} ===\n{text}")
            archivos_metadata.append(metadata)
            total_palabras += metadata["palabras"]
            total_caracteres += metadata["caracteres"]
            if metadata.get("ocr_tiempo_excedido"):
                omitidas = metadata.get("ocr_paginas_omitidas", 0)
                errores.append({
                    "archivo": metadata["filename"],
                    "error": (
                        "OCR incompleto: se agotó el tiempo de procesamiento y "
                        f"{omitidas} página(s) escaneada(s) quedaron sin reconocer. "
                        "El texto devuelto es parcial."
                    ),
                })
        except HTTPException as e:
            errores.append({
                "archivo": file.filename or "desconocido",
                "error": e.detail
            })

    # Si todos los archivos fallaron, retornar error
    if not textos and errores:
        raise HTTPException(
            status_code=400,
            detail={
                "mensaje": "Ningún archivo pudo ser procesado.",
                "errores": errores
            }
        )

    texto_combinado = "\n\n".join(textos)

    response = {
        "texto": texto_combinado,
        "archivos": archivos_metadata,
        "total_archivos": len(archivos_metadata),
        "total_palabras": total_palabras,
        "total_caracteres": total_caracteres,
    }

    # Incluir advertencias si algunos archivos fallaron
    if errores:
        response["advertencias"] = errores

    return response


class ExamenWordRequest(BaseModel):
    """Schema para solicitar la generación del Word."""
    examen: dict = Field(..., description="Datos del examen generado")
    grado: str = Field(default="", description="Nombre del grado")


@router.post("/descargar-word")
async def descargar_examen_word(
    request: ExamenWordRequest,
    _: Usuario = Depends(require_modulo("lectosistem"))
):
    """
    Genera y descarga el examen en formato Word (.docx).
    
    - **examen**: Objeto con la estructura del examen generado
    - **grado**: Nombre del grado
    
    Returns:
        Archivo Word (.docx) para descargar
    """
    try:
        # Preparar datos para el generador
        data = {
            "examen": request.examen,
            "grado": request.grado
        }
        
        # Generar el documento Word
        word_buffer = generar_examen_word(data)
        
        # Generar nombre del archivo
        titulo = request.examen.get("titulo", "examen")
        filename = f"{titulo[:50].replace(' ', '_')}.docx"
        
        return StreamingResponse(
            word_buffer,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al generar el documento Word: {str(e)}")
