"""
Servicio para generar documentos Word con el examen.
"""
from io import BytesIO
from docx import Document
from docx.shared import Pt, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from app.services.latex_word import add_latex_runs, set_cell_text, truncate_math_safe


def _respuesta_correcta_de_pregunta(pregunta: dict) -> str:
    """Obtiene la alternativa correcta cuando falta en la tabla de la IA."""
    respuesta = pregunta.get("respuesta_correcta") or pregunta.get("respuesta_esperada")
    if respuesta:
        return str(respuesta)

    for opcion in pregunta.get("opciones") or []:
        if isinstance(opcion, dict) and opcion.get("es_correcta"):
            return str(opcion.get("letra", ""))
    return ""


def _filas_tabla_respuestas(preguntas: list, tabla_respuestas: list) -> list:
    """Devuelve una fila de respuestas por cada pregunta del examen.

    Aunque se solicita a la IA una fila por pregunta, en respuestas extensas
    puede devolver una tabla incompleta. El Word debe conservar una clave
    completa: se mantienen los datos recibidos y se completan las filas que
    falten a partir de los datos de cada pregunta.
    """
    if not preguntas:
        return tabla_respuestas

    filas_por_pregunta = {
        str(fila.get("pregunta", "")).strip(): fila
        for fila in tabla_respuestas
        if isinstance(fila, dict)
    }
    filas = []
    for indice, pregunta in enumerate(preguntas, start=1):
        if not isinstance(pregunta, dict):
            continue

        numero = pregunta.get("numero", indice)
        fila = filas_por_pregunta.get(str(numero).strip(), {}).copy()
        fila["pregunta"] = numero
        if not str(fila.get("desempeno") or "").strip():
            codigo_desempeno = str(pregunta.get("desempeno_codigo") or "").strip()
            fila["desempeno"] = (
                pregunta.get("desempeno")
                or (f"({codigo_desempeno}) Desempeño asociado a la pregunta." if codigo_desempeno else "Desempeño asociado a la pregunta.")
            )
        if not str(fila.get("nivel") or "").strip():
            fila["nivel"] = pregunta.get("nivel") or pregunta.get("capacidad", "")
        if not fila.get("respuesta_correcta") and not fila.get("respuesta_esperada"):
            fila["respuesta_correcta"] = _respuesta_correcta_de_pregunta(pregunta)
        if not str(fila.get("justificacion") or "").strip():
            opcion_correcta = next(
                (
                    opcion for opcion in pregunta.get("opciones") or []
                    if isinstance(opcion, dict) and opcion.get("es_correcta")
                ),
                None,
            )
            respuesta = fila.get("respuesta_correcta") or fila.get("respuesta_esperada", "")
            texto_opcion = (opcion_correcta or {}).get("texto", "")
            detalle_opcion = f' («{texto_opcion}»)' if texto_opcion else ""
            fila["justificacion"] = (
                f"La alternativa {respuesta}{detalle_opcion} es correcta porque responde "
                "al enunciado según la información evaluada."
                if respuesta
                else "La respuesta se fundamenta en la información evaluada en el enunciado."
            )
        filas.append(fila)
    return filas


def _linea_origen(autor, fuente) -> str:
    """Línea de autor/fuente para la lectura.

    En "Generar con IA" ambos campos valen "Generado por el sistema" y se
    muestra una sola etiqueta; en "Usar mis textos" se muestran por separado
    (con "No identificada" cuando el docente no los completó).
    """
    autor = str(autor or "").strip()
    fuente = str(fuente or "").strip()
    if autor == "Generado por el sistema" and fuente == "Generado por el sistema":
        return autor
    partes = []
    if autor:
        partes.append(f"Autor: {autor}")
    if fuente:
        partes.append(f"Fuente: {fuente}")
    return " · ".join(partes)


def generar_examen_word(data: dict) -> BytesIO:
    """
    Genera un documento Word con el examen completo.
    
    Args:
        data: Diccionario con la estructura del examen generado.
        
    Returns:
        BytesIO: Buffer con el documento Word.
    """
    doc = Document()
    
    # Configurar márgenes
    sections = doc.sections
    for section in sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
    
    examen = data.get("examen", {})
    
    # Título del examen
    titulo = doc.add_heading(examen.get("titulo", "EXAMEN DE COMPRENSIÓN LECTORA"), 0)
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Grado
    grado_para = doc.add_paragraph()
    grado_run = grado_para.add_run(f"Grado: {examen.get('grado', '')}")
    grado_run.bold = True
    grado_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph()
    
    # Sección de datos del estudiante: texto fijo, no proviene de la IA.
    # generar_examen_word() es compartida por LectoSistem, MatSistem y Generador
    # (los tres pasan por POST /lectosistem/descargar-word), así que este bloque
    # se agrega siempre en el Word exportado, sin importar el módulo de origen.
    datos_table = doc.add_table(rows=1, cols=2)
    datos_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    cell1 = datos_table.rows[0].cells[0]
    cell1.text = "Apellidos y Nombres: _______________________________________"

    cell2 = datos_table.rows[0].cells[1]
    cell2.text = "Fecha: _______________________________________"
    
    doc.add_paragraph()
    
    # Instrucciones
    instrucciones_heading = doc.add_heading("INSTRUCCIONES", level=1)
    instrucciones_heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
    
    instrucciones_para = doc.add_paragraph()
    add_latex_runs(instrucciones_para, examen.get("instrucciones", "Lee atentamente el texto y responde las preguntas."))
    instrucciones_para.paragraph_format.space_after = Pt(12)

    # Lectura / situación problemática (MatSistem usa "situacion_problematica" en vez de "lectura")
    cuerpo_lectura = examen.get("lectura") or examen.get("situacion_problematica") or ""
    lectura_heading = doc.add_heading("LECTURA" if examen.get("lectura") else "SITUACIÓN PROBLEMÁTICA", level=1)

    # Origen de la lectura (LectoSistem, modo "Generar con IA"): se imprime
    # debajo del título, como en un texto publicado. Los exámenes antiguos no
    # tienen estos campos y no agregan nada.
    tema_lectura = str(examen.get("tema") or "").strip()
    autor_lectura = str(examen.get("autor") or "").strip()
    fuente_lectura = str(examen.get("fuente") or "").strip()

    if tema_lectura:
        tema_para = doc.add_paragraph()
        tema_run = tema_para.add_run(f"Tema: {tema_lectura}")
        tema_run.italic = True
        tema_run.font.size = Pt(10)
        tema_para.paragraph_format.space_after = Pt(8)

    lectura_para = doc.add_paragraph()
    add_latex_runs(lectura_para, cuerpo_lectura)
    lectura_para.paragraph_format.first_line_indent = Cm(1)
    lectura_para.paragraph_format.space_after = Pt(18)
    lectura_para.paragraph_format.line_spacing = 1.5

    metadatos_lectura = []
    lecturas_meta = examen.get("lecturas") or []
    if isinstance(lecturas_meta, list) and lecturas_meta:
        if len(lecturas_meta) == 1:
            linea = _linea_origen(
                lecturas_meta[0].get("autor"),
                lecturas_meta[0].get("fuente"),
            )
            if linea:
                metadatos_lectura.append(linea)
        else:
            for indice, lectura in enumerate(lecturas_meta, start=1):
                if not isinstance(lectura, dict):
                    continue
                linea = _linea_origen(lectura.get("autor"), lectura.get("fuente"))
                if linea:
                    titulo = str(lectura.get("titulo") or "").strip()
                    prefijo = f"Texto {indice}" + (f" ({titulo})" if titulo else "")
                    metadatos_lectura.append(f"{prefijo}: {linea}")
    else:
        linea = _linea_origen(autor_lectura, fuente_lectura)
        if linea:
            metadatos_lectura.append(linea)

    for linea in metadatos_lectura:
        metadatos_para = doc.add_paragraph()
        metadatos_run = metadatos_para.add_run(linea)
        metadatos_run.italic = True
        metadatos_run.font.size = Pt(9)
        metadatos_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        metadatos_para.paragraph_format.space_before = Pt(4)
        metadatos_para.paragraph_format.space_after = Pt(4)

    
    # Preguntas
    preguntas_heading = doc.add_heading("PREGUNTAS", level=1)
    
    preguntas = examen.get("preguntas", [])
    for pregunta in preguntas:
        # Número y nivel de la pregunta
        numero = pregunta.get("numero", "")
        nivel = pregunta.get("nivel", "")
        enunciado = pregunta.get("enunciado", "")
        
        pregunta_para = doc.add_paragraph()
        pregunta_run = pregunta_para.add_run(f"{numero}. ")
        pregunta_run.bold = True

        if nivel:
            pregunta_para.add_run(f"[{nivel}] ")
        add_latex_runs(pregunta_para, enunciado)
        pregunta_para.paragraph_format.space_before = Pt(12)

        # Opciones
        opciones = pregunta.get("opciones", [])
        for opcion in opciones:
            opcion_para = doc.add_paragraph()
            opcion_para.paragraph_format.left_indent = Cm(1)
            letra = opcion.get("letra", "")
            texto = opcion.get("texto", "")
            opcion_para.add_run(f"    {letra}) ")
            add_latex_runs(opcion_para, texto)

        doc.add_paragraph()
    
    # Separador antes de la tabla de respuestas
    doc.add_page_break()
    
    # Tabla de respuestas (para el docente)
    tabla_heading = doc.add_heading("TABLA DE RESPUESTAS (PARA EL DOCENTE)", level=1)
    tabla_heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    tabla_respuestas = _filas_tabla_respuestas(
        preguntas,
        examen.get("tabla_respuestas", []),
    )
    
    if tabla_respuestas:
        # Crear tabla
        table = doc.add_table(rows=len(tabla_respuestas) + 1, cols=5)
        table.style = 'Table Grid'
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        
        # Encabezados
        header_cells = table.rows[0].cells
        headers = ["# Pregunta", "Desempeño", "Nivel", "Respuesta", "Justificación"]
        for i, header in enumerate(headers):
            header_cells[i].text = header
            header_cells[i].paragraphs[0].runs[0].bold = True
            header_cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Datos
        for i, fila in enumerate(tabla_respuestas):
            row_cells = table.rows[i + 1].cells
            set_cell_text(row_cells[0], str(fila.get("pregunta", "")), align=WD_ALIGN_PARAGRAPH.CENTER)
            set_cell_text(row_cells[1], truncate_math_safe(fila.get("desempeno", ""), 50))
            set_cell_text(row_cells[2], fila.get("nivel", ""), align=WD_ALIGN_PARAGRAPH.CENTER)
            set_cell_text(
                row_cells[3],
                fila.get("respuesta_correcta") or fila.get("respuesta_esperada", ""),
                align=WD_ALIGN_PARAGRAPH.CENTER,
            )
            set_cell_text(row_cells[4], fila.get("justificacion", ""))
    
    # Guardar en buffer
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    
    return buffer
