from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import event
import logging
import os

from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

# Database URL — SQLite por defecto para desarrollo local
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite+aiosqlite:///./desempenos.db"
)

# Configurar connect_args según el motor
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    engine_kwargs = {}
elif "render.com" in DATABASE_URL:
    connect_args = {"ssl": "require"}
    engine_kwargs = {"pool_pre_ping": True, "pool_size": 10, "max_overflow": 20}
elif DATABASE_URL.startswith("mysql") or DATABASE_URL.startswith("mariadb"):
    connect_args = {"charset": "utf8mb4"}
    engine_kwargs = {
        "pool_pre_ping": True,
        "pool_size": 5,
        "max_overflow": 10,
        # MySQL cierra conexiones ociosas según wait_timeout (600 s en prod).
        # Reciclar antes evita errores intermitentes de conexión.
        "pool_recycle": int(os.getenv("DB_POOL_RECYCLE_SECONDS", "240")),
        "pool_timeout": 30,
    }
else:
    connect_args = {}
    engine_kwargs = {"pool_pre_ping": True, "pool_size": 10, "max_overflow": 20}

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    connect_args=connect_args,
    **engine_kwargs
)

if DATABASE_URL.startswith("sqlite"):
    # SQLite ignora las FK (y por tanto ON DELETE CASCADE) si no se activa por conexión.
    @event.listens_for(engine.sync_engine, "connect")
    def _activar_foreign_keys_sqlite(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

# Async Session factory
AsyncSessionLocal = sessionmaker(
    engine, 
    class_=AsyncSession, 
    expire_on_commit=False,
    autoflush=False
)

# Base class for models
Base = declarative_base()


async def get_db():
    """Dependency to get async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except SQLAlchemyError:
            logger.exception("Error de base de datos en la sesión")
            await session.rollback()
            raise
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Aplica migraciones de Alembic al iniciar la aplicación.

    En producción hay varios workers arrancando a la vez y todos llamarían a
    ``alembic upgrade`` en paralelo; con una migración que crea o altera tablas
    eso es una carrera real. En MySQL/MariaDB se serializa con un ``GET_LOCK``
    (el primero migra, los demás esperan y siguen). El despliegue ya aplica las
    migraciones en ``deploy.sh``, así que normalmente esto es un no-op.
    """
    import os
    from alembic.config import Config

    alembic_cfg = Config(
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "../alembic.ini")
    )
    # Ejecutar en un thread para no bloquear el event loop
    import asyncio
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, lambda: _aplicar_migraciones(alembic_cfg))


def _aplicar_migraciones(alembic_cfg) -> None:
    """``alembic upgrade head`` con lock de servidor cuando el motor lo permite."""
    from alembic import command
    from sqlalchemy import create_engine, text

    url = DATABASE_URL
    if not (url.startswith("mysql") or url.startswith("mariadb")):
        command.upgrade(alembic_cfg, "head")
        return

    sync_url = (
        url.replace("+aiomysql", "+pymysql")
        .replace("+asyncmy", "+pymysql")
        .replace("+aiomariadb", "+pymysql")
    )
    engine = create_engine(sync_url, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            obtenido = conn.execute(text("SELECT GET_LOCK('sieva_alembic', 120)")).scalar()
            if not obtenido:
                logger.warning(
                    "Migraciones: otro worker tiene el lock, se omite el upgrade en este proceso"
                )
                return
            try:
                command.upgrade(alembic_cfg, "head")
            finally:
                conn.execute(text("SELECT RELEASE_LOCK('sieva_alembic')"))
    finally:
        engine.dispose()
