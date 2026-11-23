"""
Genera el reporte de usuarios y credenciales de los participantes del
lanzamiento de SIEVA, agrupado por institución educativa de origen y grado.

Los códigos de acceso son los mismos que asigna
`scripts.importar_participantes_lanzamiento.py` (deterministas), por lo que el
reporte se puede imprimir y entregar antes de ejecutar la carga.

Uso:
    cd backend
    ./venv/bin/python -m scripts.reporte_credenciales
    ./venv/bin/python -m scripts.reporte_credenciales --seccion LANZ --password SIEVA2026

Genera:
    exports/reporte_credenciales_lanzamiento.xlsx
    exports/reporte_credenciales_lanzamiento.md
"""
import argparse
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from scripts.importar_participantes_lanzamiento import (
    CODIGO_INICIO,
    CODIGO_PREFIJO,
    GRADO_NOMBRE,
    IE_CODIGO,
    IE_NOMBRE,
    PARTICIPANTES,
    PASSWORD_ESTUDIANTES,
    SECCION,
    codigo_participante,
)

EXPORTS = Path(__file__).resolve().parents[2] / "exports"

GRADO_CORTO = "2° de secundaria"

CABECERAS = ["N°", "Código", "Apellidos", "Nombres", "DNI", "Usuario", "Contraseña", "Sección origen"]
ANCHOS = [5, 11, 32, 30, 11, 14, 14, 15]


def construir_filas(prefijo: str, password: str, inicio: int = CODIGO_INICIO) -> list[dict]:
    """Arma las filas del reporte, en el mismo orden que la carga."""
    filas = []
    for indice, (ie_origen, seccion_origen, apellidos, nombres, dni) in enumerate(PARTICIPANTES, start=1):
        codigo = codigo_participante(indice, prefijo, inicio) or ""
        filas.append({
            "n": indice,
            "codigo": codigo,
            "apellidos": apellidos,
            "nombres": nombres,
            "dni": dni or "",
            "usuario": dni or codigo,
            "password": password,
            "ie_origen": ie_origen,
            "seccion_origen": seccion_origen,
        })
    return filas


def agrupar(filas: list[dict]) -> dict[str, list[dict]]:
    grupos: dict[str, list[dict]] = {}
    for fila in filas:
        grupos.setdefault(fila["ie_origen"], []).append(fila)
    return grupos


def nombre_hoja(ie: str) -> str:
    limpio = ie.replace("/", "-").replace("\\", "-").replace("*", "").replace("?", "")
    return limpio[:31]


def slug(texto: str) -> str:
    """Nombre de archivo seguro: sin tildes, sin puntos y con guiones bajos."""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"[^A-Za-z0-9]+", "_", sin_tildes.replace(".", "")).strip("_").upper()


NOTAS = {
    "GUE LEONCIO PRADO": (
        "Importante: estos alumnos ya tenían cuenta en Leoncio Prado (códigos EST00xx). "
        "En el evento deben ingresar con el código NUEVO de esta hoja, no con el anterior."
    ),
}


def escribir_hoja(ws, ie: str, filas: list[dict], password: str, nota: str | None = None) -> None:
    titulo = Font(bold=True, size=14, color="0F766E")
    sub = Font(bold=True, size=10, color="475569")
    cab = Font(bold=True, size=10, color="FFFFFF")
    relleno = PatternFill("solid", fgColor="0D9488")
    borde = Border(*[Side(style="thin", color="CBD5E1")] * 4)
    centro = Alignment(horizontal="center", vertical="center")
    izq = Alignment(horizontal="left", vertical="center")

    ws["A1"] = ie
    ws["A1"].font = titulo
    ws["A2"] = f"Grado: {GRADO_NOMBRE} · Sección SIEVA: {SECCION} · Año escolar 2026"
    ws["A2"].font = sub
    ws["A3"] = f"Usuarios: DNI (si lo tiene) o código de acceso · Contraseña: {password}"
    ws["A3"].font = sub
    if nota:
        ws["A4"] = nota
        ws["A4"].font = Font(bold=True, size=9, color="B91C1C")

    fila_cab = 6 if nota else 5
    for col, (texto, ancho) in enumerate(zip(CABECERAS, ANCHOS), start=1):
        celda = ws.cell(row=fila_cab, column=col, value=texto)
        celda.font = cab
        celda.fill = relleno
        celda.alignment = centro
        celda.border = borde
        ws.column_dimensions[get_column_letter(col)].width = ancho

    for i, fila in enumerate(filas, start=fila_cab + 1):
        valores = [fila["n"], fila["codigo"], fila["apellidos"], fila["nombres"],
                   fila["dni"] or "—", fila["usuario"], fila["password"], fila["seccion_origen"]]
        for col, valor in enumerate(valores, start=1):
            celda = ws.cell(row=i, column=col, value=valor)
            celda.border = borde
            celda.alignment = izq if col in (3, 4) else centro

    ws.freeze_panes = f"A{fila_cab + 1}"
    ws.auto_filter.ref = f"A{fila_cab}:{get_column_letter(len(CABECERAS))}{fila_cab + len(filas)}"

    # Impresión: horizontal, ajustado al ancho, con la cabecera repetida
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_title_rows = f"{fila_cab}:{fila_cab}"
    ws.print_options.horizontalCentered = True
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5


def escribir_resumen(
    ws, grupos: dict[str, list[dict]], password: str, prefijo: str, inicio: int = CODIGO_INICIO
) -> None:
    titulo = Font(bold=True, size=14, color="0F766E")
    cab = Font(bold=True, size=10, color="FFFFFF")
    relleno = PatternFill("solid", fgColor="0D9488")
    borde = Border(*[Side(style="thin", color="CBD5E1")] * 4)

    ws["A1"] = "PARTICIPANTES DEL LANZAMIENTO SIEVA — RESUMEN"
    ws["A1"].font = titulo
    ws["A2"] = f"Institución destino: {IE_NOMBRE} ({IE_CODIGO})"
    ws["A3"] = f"Grado: {GRADO_NOMBRE} · Sección: {SECCION} · Contraseña común: {password}"
    ws["A4"] = f"Códigos de acceso: {prefijo}{inicio:04d} en adelante"

    fila = 6
    encabezados = ["Institución de origen", "Grado", "Alumnos", "Con DNI", "Sin DNI"]
    for col, texto in enumerate(encabezados, start=1):
        celda = ws.cell(row=fila, column=col, value=texto)
        celda.font = cab
        celda.fill = relleno
        celda.border = borde

    for ie, filas in grupos.items():
        fila += 1
        con_dni = sum(1 for f in filas if f["dni"])
        valores = [ie, GRADO_CORTO, len(filas), con_dni, len(filas) - con_dni]
        for col, valor in enumerate(valores, start=1):
            celda = ws.cell(row=fila, column=col, value=valor)
            celda.border = borde

    fila += 1
    total = sum(len(f) for f in grupos.values())
    con_dni = sum(1 for f in grupos.values() for x in f if x["dni"])
    for col, valor in enumerate(["TOTAL", GRADO_CORTO, total, con_dni, total - con_dni], start=1):
        celda = ws.cell(row=fila, column=col, value=valor)
        celda.font = Font(bold=True)
        celda.border = borde

    for col, ancho in enumerate([34, 20, 10, 10, 10], start=1):
        ws.column_dimensions[get_column_letter(col)].width = ancho

    ws.page_setup.orientation = "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1


def markdown(
    grupos: dict[str, list[dict]], password: str, prefijo: str, inicio: int = CODIGO_INICIO
) -> str:
    lineas = [
        "# Participantes del lanzamiento SIEVA — credenciales",
        "",
        f"- **Institución destino:** {IE_NOMBRE} (`{IE_CODIGO}`)",
        f"- **Grado:** {GRADO_NOMBRE} · **Sección:** {SECCION}",
        f"- **Contraseña común:** `{password}`",
        f"- **Códigos de acceso:** `{prefijo}{inicio:04d}` en adelante",
        "- **Usuario:** el DNI si el alumno lo tiene; si no, su código de acceso.",
        "",
    ]
    total = sum(len(f) for f in grupos.values())
    lineas.append(f"**Total de participantes: {total}**")
    lineas.append("")

    for ie, filas in grupos.items():
        con_dni = sum(1 for f in filas if f["dni"])
        lineas.append(f"## {ie} — {GRADO_CORTO} ({len(filas)} alumnos, {con_dni} con DNI)")
        lineas.append("")
        lineas.append("| N° | Código | Apellidos | Nombres | DNI | Usuario | Contraseña |")
        lineas.append("|---:|---|---|---|---|---|---|")
        for f in filas:
            lineas.append(
                f"| {f['n']} | {f['codigo']} | {f['apellidos']} | {f['nombres']} | "
                f"{f['dni'] or '—'} | `{f['usuario']}` | `{f['password']}` |"
            )
        lineas.append("")
    return "\n".join(lineas)


def generar_separados(
    grupos: dict[str, list[dict]],
    password: str,
    prefijo: str,
    carpeta: Path,
    inicio: int = CODIGO_INICIO,
) -> list[Path]:
    """Un archivo Excel independiente por institución educativa."""
    carpeta.mkdir(parents=True, exist_ok=True)
    generados: list[Path] = []

    # Resumen general como archivo aparte
    wb = Workbook()
    ws = wb.active
    ws.title = "Resumen"
    escribir_resumen(ws, grupos, password, prefijo, inicio)
    ruta = carpeta / "00_RESUMEN.xlsx"
    wb.save(ruta)
    generados.append(ruta)

    for indice, (ie, filas_ie) in enumerate(grupos.items(), start=1):
        wb = Workbook()
        ws = wb.active
        ws.title = nombre_hoja(ie)
        escribir_hoja(ws, ie, filas_ie, password, NOTAS.get(ie))
        ruta = carpeta / f"{indice:02d}_{slug(ie)}.xlsx"
        wb.save(ruta)
        generados.append(ruta)

    return generados


def main() -> int:
    parser = argparse.ArgumentParser(description="Reporte de credenciales de los participantes del lanzamiento.")
    parser.add_argument("--prefijo", default=CODIGO_PREFIJO)
    parser.add_argument(
        "--inicio",
        type=int,
        default=CODIGO_INICIO,
        help=f"Primer número de código (por defecto {CODIGO_INICIO}: continúa tras EST0230)",
    )
    parser.add_argument("--password", default=PASSWORD_ESTUDIANTES)
    parser.add_argument("--salida", default=None, help="Ruta base de salida (sin extensión)")
    parser.add_argument(
        "--separados",
        default=None,
        help="Carpeta donde generar un archivo por institución (además del consolidado)",
    )
    args = parser.parse_args()

    filas = construir_filas(args.prefijo, args.password, args.inicio)
    grupos = agrupar(filas)

    base = Path(args.salida) if args.salida else EXPORTS / "reporte_credenciales_lanzamiento"
    base.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    resumen = wb.active
    resumen.title = "Resumen"
    escribir_resumen(resumen, grupos, args.password, args.prefijo, args.inicio)

    for ie, filas_ie in grupos.items():
        ws = wb.create_sheet(nombre_hoja(ie))
        escribir_hoja(ws, ie, filas_ie, args.password, NOTAS.get(ie))

    xlsx = base.with_suffix(".xlsx")
    wb.save(xlsx)

    md = base.with_suffix(".md")
    contenido = markdown(grupos, args.password, args.prefijo, args.inicio)
    md.write_text(contenido, encoding="utf-8")

    print(contenido)
    print(f"\nArchivos generados:\n  {xlsx}\n  {md}")

    if args.separados:
        carpeta = Path(args.separados)
        separados = generar_separados(grupos, args.password, args.prefijo, carpeta, args.inicio)
        print(f"\nArchivos por institución en {carpeta}:")
        for ruta in separados:
            print(f"  {ruta.name}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
