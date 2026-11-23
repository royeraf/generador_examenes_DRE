"""
Carga los estudiantes de los listados del lanzamiento de SIEVA en una
institución educativa única (no en su IE de origen).

Por qué una IE única: el docente solo puede asignar exámenes dentro de su
propia institución, grado y sección. Al dejar a todos los participantes en la
misma IE + grado + sección, un único usuario responsable les asigna un examen
a todos con una sola asignación.

Los estudiantes quedan a cargo (creado_por) del usuario indicado con
--docente-dni (por defecto 22530469). Ese usuario debe existir y tener un rol
que pueda crear estudiantes y asignar exámenes.

Los códigos de acceso son deterministas (EST0231, EST0232, ...) para poder
entregar las credenciales impresas antes del evento. Se continúa la numeración
de producción (que ya llega a EST0230) para no reutilizar códigos existentes.

El script es idempotente:
  - Omite estudiantes cuyo DNI ya exista en el sistema.
  - Omite estudiantes sin DNI cuyo nombre completo ya exista en la IE destino.

Uso:
    cd backend
    ./venv/bin/python -m scripts.importar_participantes_lanzamiento --dry-run
    ./venv/bin/python -m scripts.importar_participantes_lanzamiento

Opciones útiles:
    --seccion LANZ              Sección única para todos los participantes
    --año-escolar 2026
    --password-estudiantes ...  Contraseña común de los estudiantes (sieva2026)
    --docente-dni 22530469      Usuario responsable (debe existir)
    --codigo-prefijo EST        Prefijo de los códigos de acceso
    --codigo-inicio 231         Primer número de código (continúa tras EST0230)
    --ie-nombre "..." --ie-codigo ...
    --reasignar-docente         Mueve al responsable a la IE del lanzamiento
    --csv ../exports/participantes_lanzamiento.csv
"""
import argparse
import asyncio
import csv
import os
import sys
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select

from app.core import config  # noqa: F401  (carga el .env antes de leer DATABASE_URL)
from app.core.database import AsyncSessionLocal
from app.models.db_models import Grado, InstitucionEducativa, InstitucionNivel, Ugel
from app.models.estudiante import Estudiante
from app.models.usuario import Usuario
from app.models import ubigeo  # noqa: F401  (registra Provincia/Distrito para las relaciones)
from app.services.estudiante_service import estudiante_service

# ─── Parámetros por defecto ──────────────────────────────────────────────────

IE_NOMBRE = "PARTICIPANTES LANZAMIENTO SIEVA"
IE_CODIGO = "SIEVA-LANZ"
UGEL_NOMBRE = "UGEL Huánuco"
GRADO_NOMBRE = "SEGUNDO GRADO DE SECUNDARIA"
SECCION = "LANZ"
DOCENTE_DNI = "22530469"
PASSWORD_ESTUDIANTES = "sieva2026"
CODIGO_PREFIJO = "EST"
# Producción ya usa EST0001..EST0230, así que la carga continúa en EST0231.
CODIGO_INICIO = 231

ROLES_CREADORES = {
    "docente", "auxiliar", "director",
    "especialista_dre_comunicacion", "especialista_dre_matematica",
}

# ─── Padrón de participantes (fuente: /home/royer/Desktop/subir_sieva) ───────
# (IE de origen, sección de origen, apellidos, nombres, DNI)
PARTICIPANTES = [
    # ── I.E. Juana Moreno (12) ──
    ("I.E. JUANA MORENO", "-", "VICTORIO ADRIANO", "JHANDY", None),
    ("I.E. JUANA MORENO", "-", "TRINIDAD YANAC", "MARJORIE SOLANSH", None),
    ("I.E. JUANA MORENO", "-", "SEBASTIAN PRESENTACION", "SHEYVI LAIA", None),
    ("I.E. JUANA MORENO", "-", "SANCHEZ MORENO", "AKEMY SAMIRA", None),
    ("I.E. JUANA MORENO", "-", "RUFINO ROMERO", "YHOJAR", None),
    ("I.E. JUANA MORENO", "-", "RAMOS GREGORIO", "TAYLOR YALE JHONNY", None),
    ("I.E. JUANA MORENO", "-", "FALCON NIETO", "ALLISON CARMEN", None),
    ("I.E. JUANA MORENO", "-", "CASIMIRO MONTOYA", "WHUILI JHIRE", None),
    ("I.E. JUANA MORENO", "-", "DAVILA MENDEZ", "SEBASTIAN DANIEL", None),
    ("I.E. JUANA MORENO", "-", "FARGE CLEMENTE", "NESSAÚ ANGELO", None),
    ("I.E. JUANA MORENO", "-", "FIGUEROA CALERO", "HILARY MISHEL", None),
    ("I.E. JUANA MORENO", "-", "VALLE ILLATOPA", "JORDY SAMIR", None),
    # ── I.E. Hermilio Valdizán (12) ──
    ("I.E. HERMILIO VALDIZÁN", "2° A", "Espera Jesús", "Sahely", None),
    ("I.E. HERMILIO VALDIZÁN", "2° A", "Rufino Valerio", "Ivan", None),
    ("I.E. HERMILIO VALDIZÁN", "2° A", "Sugaste Sanchez", "José", None),
    ("I.E. HERMILIO VALDIZÁN", "2° A", "Vargas Fretel", "Emerson", None),
    ("I.E. HERMILIO VALDIZÁN", "2° B", "Alvarado Guillermo", "Luana", None),
    ("I.E. HERMILIO VALDIZÁN", "2° B", "Calixto Vera", "Natalie", None),
    ("I.E. HERMILIO VALDIZÁN", "2° C", "Vargas Alpes", "Maximiliano", None),
    ("I.E. HERMILIO VALDIZÁN", "2° D", "ROJAS SIVIRA", "CHRISSTIAN DENIER", None),
    ("I.E. HERMILIO VALDIZÁN", "2° D", "LIBERATO TADEO", "ANHELI KIARA", None),
    ("I.E. HERMILIO VALDIZÁN", "2° E", "MONTOYA ALEJO", "YOSELI SHIOMARA", None),
    ("I.E. HERMILIO VALDIZÁN", "2° E", "ARRIAGA VENTURA", "JOSUE ELIAB", None),
    ("I.E. HERMILIO VALDIZÁN", "2° H", "ELESCANO CHAVEZ", "CESCIA JEMIMA", None),
    # ── GUE Leoncio Prado — relación de alumnos del 2° grado (15) ──
    # (verificado en producción: 10 de estos 15 ya existen en la plataforma
    #  bajo GRAN UNIDAD ESCOLAR LEONCIO PRADO, con la misma sección)
    ("GUE LEONCIO PRADO", "2° A", "VALCARCEL PAIMA", "LEONCIO JESUS", None),
    ("GUE LEONCIO PRADO", "2° A", "AGUIRRE CIPRIANO", "ANGIE YUDELSI", None),
    ("GUE LEONCIO PRADO", "2° B", "ESTEBAN PAPA", "LUIS MANUEL", None),
    ("GUE LEONCIO PRADO", "2° B", "LAVADO ZEVALLOS", "ANTHONY THIERRY", None),
    ("GUE LEONCIO PRADO", "2° C", "LOZAN DEL AGUILA", "ALAN GHAEL", None),
    ("GUE LEONCIO PRADO", "2° C", "CESPEDES ROJAS", "JOSEPH SANTIAGO", None),
    ("GUE LEONCIO PRADO", "2° D", "ANAYA VIZCAYA", "VICTOR DANIEL", None),
    ("GUE LEONCIO PRADO", "2° D", "MEZA ATENCIA", "PYLAR", None),
    ("GUE LEONCIO PRADO", "2° E", "CARDENAS TUMBAY", "NEYMAR ALEXIS", None),
    ("GUE LEONCIO PRADO", "2° E", "YANTAS MATEO", "KAMILA SAHORY", None),
    ("GUE LEONCIO PRADO", "2° H", "BAJONERO TOLENTINO", "ANDY PAOLO", None),
    ("GUE LEONCIO PRADO", "2° H", "LUNA CELEDONIO", "GEAN FRANCO", None),
    ("GUE LEONCIO PRADO", "2° I", "LUCAS LAMA", "JHORDY DANIEL LU", None),
    ("GUE LEONCIO PRADO", "2° I", "PARAVE RIVERA", "ASHLEY NAOMY", None),
    ("GUE LEONCIO PRADO", "2° I", "POZO RIVERA", "LELIA AUREA MARÍA", None),
    # ── I.E. ILLATHUPA — nómina SIAGIE 2° D (14, con DNI) ──
    ("I.E. ILLATHUPA", "2° D", "APOLINARIO ORTIZ", "ALEXIS ROMER", "30623103"),
    ("I.E. ILLATHUPA", "2° D", "AYALA ZEVALLOS", "HIROSHI SAKURO", "26937895"),
    ("I.E. ILLATHUPA", "2° D", "BRAVO DIAZ", "LUCIANO KALEB", "27615322"),
    ("I.E. ILLATHUPA", "2° D", "CHAVEZ MEZA", "GEMMILL GUIRALDY", "28194402"),
    ("I.E. ILLATHUPA", "2° D", "CIELO FERNANDEZ", "ANGELES ALEXANDER", "29829293"),
    ("I.E. ILLATHUPA", "2° D", "CORDOVA SHICA", "SHELVIN SAMIR", "27962206"),
    ("I.E. ILLATHUPA", "2° D", "DEL AGUILA VILCA", "ADRIANA ALEXA VALENTINA", "27695364"),
    ("I.E. ILLATHUPA", "2° D", "DOROTEO PRESENTACION", "YARIMELI KIMBERLY", "28822415"),
    ("I.E. ILLATHUPA", "2° D", "INOCENCIO ESPINOZA", "KATHIUZCA ZAYUMI", "29471326"),
    ("I.E. ILLATHUPA", "2° D", "MUÑOZ SEBASTIAN", "JESÚS RAÚL", "28114672"),
    ("I.E. ILLATHUPA", "2° D", "NAZARIO VILCA", "YAN MARCO", "29002503"),
    ("I.E. ILLATHUPA", "2° D", "NUÑEZ VELEZ DE VILLA", "GIANFRANCO CHRISTOPHER", "28701310"),
    ("I.E. ILLATHUPA", "2° D", "ROBLES ZEVALLOS", "ADSUMI MALUID", "27629974"),
    ("I.E. ILLATHUPA", "2° D", "ROJAS CALDERON", "SARAHI ASTRID", "27160370"),
    # ── GUE Leoncio Prado — agregados después del cierre del padrón (3) ──
    # Ya existen en la plataforma con su DNI (cuenta institucional en GUE
    # Leoncio Prado: EST0044, EST0032 y EST0219), así que se registran sin DNI
    # para no violar uq_estudiante_dni. Entran al evento con su código nuevo.
    ("GUE LEONCIO PRADO", "2° B", "COTRINA PEREZ", "Dasha Alissa", None),
    ("GUE LEONCIO PRADO", "2° A", "TOLENTINO AYRA", "Ana Paula", None),
    ("GUE LEONCIO PRADO", "2° D", "PULGAR BASILIO", "Itzel Abigail", None),
]


def codigo_participante(indice: int, prefijo: str, inicio: int = CODIGO_INICIO) -> Optional[str]:
    """Código determinista por posición en el padrón (1-based).

    Con prefijo "EST" e inicio 231 produce EST0231, EST0232, ... (continúa la
    numeración que ya existe en producción en vez de reutilizar EST0001).
    """
    if not prefijo:
        return None
    return f"{prefijo}{inicio + indice - 1:04d}"


def normalizar(valor: Optional[str]) -> str:
    """Mayúsculas, sin tildes y con espacios colapsados."""
    if not valor:
        return ""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", valor) if unicodedata.category(c) != "Mn"
    )
    return " ".join(sin_tildes.upper().split())


def clave_nombre(apellidos: str, nombres: str) -> tuple[str, str]:
    return (normalizar(apellidos), normalizar(nombres))


# ─── Helpers de BD ───────────────────────────────────────────────────────────

async def get_or_create_ie(db, nombre: str, codigo: str, ugel_id: int, dry_run: bool) -> InstitucionEducativa:
    r = await db.execute(select(InstitucionEducativa).where(InstitucionEducativa.codigo_modular == codigo))
    ie = r.scalars().first()
    if ie:
        print(f"  · IE ya existe: [{ie.codigo_modular}] {ie.nombre} (id={ie.id})")
        return ie

    print(f"  + Creando IE [{codigo}] {nombre}")
    if dry_run:
        return InstitucionEducativa(codigo_modular=codigo, nombre=nombre, ugel_id=ugel_id)

    ie = InstitucionEducativa(
        codigo_modular=codigo,
        nombre=nombre,
        ugel_id=ugel_id,
        direccion="Sede virtual — lanzamiento de plataformas SIEVA",
        is_active=True,
    )
    db.add(ie)
    await db.flush()
    db.add(InstitucionNivel(institucion_id=ie.id, nivel="secundaria"))
    await db.flush()
    return ie


async def get_responsable(db, dni: str, ie: InstitucionEducativa, reasignar: bool, dry_run: bool) -> Usuario:
    """Devuelve el usuario que quedará a cargo de los estudiantes."""
    r = await db.execute(select(Usuario).where(Usuario.dni == dni))
    usuario = r.scalars().first()
    if not usuario:
        raise SystemExit(
            f"ERROR: no existe un usuario con DNI {dni}. "
            "Créalo primero o indica otro con --docente-dni."
        )

    rol = usuario.rol_codigo
    if rol not in ROLES_CREADORES:
        raise SystemExit(
            f"ERROR: el usuario {dni} tiene el rol '{rol}', que no puede crear estudiantes. "
            f"Roles válidos: {', '.join(sorted(ROLES_CREADORES))}."
        )

    print(f"  · Responsable: {usuario.apellidos}, {usuario.nombres} (DNI {usuario.dni}, rol {rol}, id={usuario.id})")

    if not dry_run and getattr(ie, "id", None):
        if usuario.institucion_educativa_id == ie.id:
            print(f"  · Ya está asignado a la IE del lanzamiento")
        elif usuario.institucion_educativa_id is None or reasignar:
            anterior = usuario.institucion_educativa_id
            usuario.institucion_educativa_id = ie.id
            print(
                f"  + Asignado a la IE del lanzamiento (id={ie.id})"
                + (f" — antes tenía la IE {anterior}" if anterior else "")
            )
        else:
            raise SystemExit(
                f"ERROR: el usuario {dni} ya pertenece a otra IE (id={usuario.institucion_educativa_id}). "
                "Para asignar exámenes a estos estudiantes su IE debe ser la del lanzamiento.\n"
                "  · Ejecuta con --reasignar-docente si estás seguro de moverlo, o\n"
                "  · usa --docente-dni con una cuenta sin IE."
            )
    return usuario


# ─── Main ────────────────────────────────────────────────────────────────────

async def main() -> int:
    parser = argparse.ArgumentParser(description="Carga los participantes del lanzamiento de SIEVA en una IE única.")
    parser.add_argument("--ie-nombre", default=IE_NOMBRE)
    parser.add_argument("--ie-codigo", default=IE_CODIGO)
    parser.add_argument("--ugel", default=UGEL_NOMBRE)
    parser.add_argument("--grado", default=GRADO_NOMBRE)
    parser.add_argument("--seccion", default=SECCION)
    parser.add_argument("--año-escolar", dest="año_escolar", type=int, default=datetime.now().year)
    parser.add_argument("--password-estudiantes", default=PASSWORD_ESTUDIANTES)
    parser.add_argument("--docente-dni", default=DOCENTE_DNI, help="Usuario responsable de los estudiantes (debe existir)")
    parser.add_argument("--codigo-prefijo", default=CODIGO_PREFIJO, help='Prefijo de códigos de acceso ("" = automático EST####)')
    parser.add_argument(
        "--codigo-inicio",
        type=int,
        default=CODIGO_INICIO,
        help=f"Número del primer código (por defecto {CODIGO_INICIO}: continúa tras EST0230)",
    )
    parser.add_argument("--reasignar-docente", action="store_true", help="Mueve al responsable a la IE del lanzamiento")
    parser.add_argument("--csv", default=None, help="Ruta del CSV de credenciales a generar")
    parser.add_argument("--dry-run", action="store_true", help="No escribe nada en la base de datos")
    args = parser.parse_args()

    print("=== Carga de participantes del lanzamiento SIEVA ===")
    if args.dry_run:
        print("(modo simulación: no se escribirá nada)\n")

    async with AsyncSessionLocal() as db:
        ugel_r = await db.execute(select(Ugel).where(Ugel.nombre == args.ugel))
        ugel = ugel_r.scalars().first()
        if not ugel:
            print(f"ERROR: no existe la UGEL '{args.ugel}'")
            return 1

        grado_r = await db.execute(select(Grado).where(Grado.nombre == args.grado))
        grado = grado_r.scalars().first()
        if not grado:
            print(f"ERROR: no existe el grado '{args.grado}'")
            return 1

        print(f"UGEL: {ugel.nombre} (id={ugel.id})")
        print(f"Grado: {grado.nombre} (id={grado.id})")
        print(f"Sección destino: {args.seccion} · Año escolar: {args.año_escolar}\n")

        ie = await get_or_create_ie(db, args.ie_nombre, args.ie_codigo, ugel.id, args.dry_run)
        responsable = await get_responsable(db, args.docente_dni, ie, args.reasignar_docente, args.dry_run)

        # Estudiantes ya existentes en la IE destino (para deduplicar los que no tienen DNI)
        existentes_por_nombre: set[tuple[str, str]] = set()
        if getattr(ie, "id", None):
            r = await db.execute(
                select(Estudiante.apellidos, Estudiante.nombres).where(
                    Estudiante.institucion_educativa_id == ie.id
                )
            )
            existentes_por_nombre = {clave_nombre(a, n) for a, n in r.all()}

        creados: list[dict] = []
        omitidos: list[str] = []
        errores: list[str] = []

        for indice, (ie_origen, seccion_origen, apellidos, nombres, dni) in enumerate(PARTICIPANTES, start=1):
            codigo = codigo_participante(indice, args.codigo_prefijo, args.codigo_inicio)

            if dni:
                r = await db.execute(select(Estudiante.id).where(Estudiante.dni == dni))
                if r.scalar():
                    omitidos.append(f"{apellidos}, {nombres} — DNI {dni} ya registrado")
                    continue
            else:
                clave = clave_nombre(apellidos, nombres)
                if clave in existentes_por_nombre:
                    omitidos.append(f"{apellidos}, {nombres} — ya existe en la IE destino")
                    continue
                existentes_por_nombre.add(clave)

            # Los códigos son únicos a nivel global: se valida también en --dry-run
            if codigo:
                r = await db.execute(
                    select(Estudiante.id).where(Estudiante.codigo_estudiante == codigo)
                )
                if r.scalar():
                    errores.append(f"{apellidos}, {nombres} — el código {codigo} ya está en uso")
                    continue

            if args.dry_run:
                creados.append({
                    "codigo_estudiante": codigo or "(automático)",
                    "apellidos": apellidos,
                    "nombres": nombres,
                    "dni": dni or "",
                    "ie_origen": ie_origen,
                    "seccion_origen": seccion_origen,
                    "password": args.password_estudiantes,
                })
                continue

            try:
                est = await estudiante_service.crear_estudiante(
                    db,
                    dni=dni,
                    nombres=nombres,
                    apellidos=apellidos,
                    password=args.password_estudiantes,
                    institucion_educativa_id=ie.id,
                    creado_por_id=responsable.id,
                    is_active=True,
                    codigo_estudiante=codigo,
                    grado_id=grado.id,
                    seccion=args.seccion,
                    año_escolar=args.año_escolar,
                    ugel_id=ugel.id,
                )
            except ValueError as exc:
                errores.append(f"{apellidos}, {nombres} — {exc}")
                continue

            creados.append({
                "codigo_estudiante": est.codigo_estudiante,
                "apellidos": apellidos,
                "nombres": nombres,
                "dni": dni or "",
                "ie_origen": ie_origen,
                "seccion_origen": seccion_origen,
                "password": args.password_estudiantes,
            })

        if args.dry_run:
            await db.rollback()
        else:
            await db.commit()

        # ─── Resumen ───
        print(f"\nCreados:  {len(creados)}")
        print(f"Omitidos: {len(omitidos)}")
        if errores:
            print(f"Errores:  {len(errores)}")

        for linea in omitidos:
            print(f"  - omitido: {linea}")
        for linea in errores:
            print(f"  ! error:   {linea}")

        if creados:
            print("\nListado:")
            print(f"  {'CÓDIGO':<10} {'APELLIDOS':<32} {'NOMBRES':<28} {'DNI':<10} ORIGEN")
            for c in creados:
                origen = f"{c['ie_origen']} {c['seccion_origen']}".strip()
                print(
                    f"  {c['codigo_estudiante']:<10} {c['apellidos'][:31]:<32} "
                    f"{c['nombres'][:27]:<28} {(c['dni'] or '—'):<10} {origen}"
                )

        if not args.dry_run and creados:
            destino = Path(args.csv) if args.csv else Path(__file__).resolve().parents[2] / "exports" / "participantes_lanzamiento.csv"
            destino.parent.mkdir(parents=True, exist_ok=True)
            with destino.open("w", newline="", encoding="utf-8-sig") as fh:
                writer = csv.DictWriter(
                    fh,
                    fieldnames=["codigo_estudiante", "apellidos", "nombres", "dni",
                                "ie_origen", "seccion_origen", "password"],
                )
                writer.writeheader()
                writer.writerows(creados)
            print(f"\nCredenciales exportadas a: {destino}")

        if not args.dry_run:
            print("\nSiguiente paso:")
            print(f"  1. Ingresar con el usuario responsable (DNI {args.docente_dni})")
            print(f"  2. Asignar el examen a {grado.nombre} — sección {args.seccion}")
            print(f"  3. Entregar a cada estudiante su código de acceso y la contraseña {args.password_estudiantes}")

        return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
