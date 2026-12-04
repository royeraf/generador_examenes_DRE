from pydantic_settings import BaseSettings
from functools import lru_cache
import os
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Keys
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

    # Google Gemini - clave principal + contingencias (misma cuota gratuita
    # se agota rápido en free tier; se rota a la siguiente clave en un 429)
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    google_api_key_2: str = os.getenv("GOOGLE_API_KEY_2", "")
    google_api_key_3: str = os.getenv("GOOGLE_API_KEY_3", "")

    # Modelos Gemini en orden de preferencia. Google retira modelos del free
    # tier (404 "no longer available to new users") y los nuevos suelen volver
    # 503 por alta demanda, así que se baja a la siguiente opción y finalmente
    # se reintenta un segundo pase. Se sobreescribe con GEMINI_MODELS=a,b,c
    #
    # Lista revisada contra la documentación oficial (noviembre 2026):
    # - gemini-3.6-flash: estable, reemplazo recomendado de 3-flash-preview.
    # - gemini-3.5-flash-lite: estable, rápida y económica (sin thinking).
    # - gemini-3-flash-preview: preview vigente, buen respaldo.
    # - gemini-3.1-flash-lite: estable hasta mayo 2027.
    # - gemini-3.8-flash: estable más reciente de la familia 3.x.
    # Se excluyen gemini-2.5-flash (deprecado; desde el 1-dic-2026 enruta a
    # 3.5-flash-lite), gemini-3.1-flash-lite-preview (apagado) y Gemini 4
    # (disponible, pero nuestras claves reciben 429 por cuota).
    gemini_models: str = os.getenv(
        "GEMINI_MODELS",
        "gemini-3.6-flash,gemini-3.5-flash-lite,gemini-3-flash-preview,"
        "gemini-3.1-flash-lite,gemini-3.8-flash",
    )

    # Consulta DNI (RENIEC) - fuente principal + contingencias
    reniec_api_url: str = os.getenv("RENIEC_API_URL", "https://api.decolecta.com/v1/reniec/dni")
    reniec_api_token: str = os.getenv("RENIEC_API_TOKEN", "")
    perudevs_dni_url: str = os.getenv("PERUDEVS_DNI_URL", "https://api.perudevs.com/api/v1/dni/simple")
    perudevs_dni_token: str = os.getenv("PERUDEVS_DNI_TOKEN", "")
    apiperu_dni_url: str = os.getenv("APIPERU_DNI_URL", "https://apiperu.dev/api/dni")
    apiperu_dni_token: str = os.getenv("APIPERU_DNI_TOKEN", "")
    
    # App settings
    app_name: str = "Generador de Preguntas DREHCO"
    debug: bool = False

    # CORS settings
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "https://sieva.drehuanuco.gob.pe",
        "http://sieva.drehuanuco.gob.pe"
    ]

    # Base de datos
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/lectosistem_dre"
    )

    # Security
    secret_key: str = os.getenv("SECRET_KEY", "your-secret-key-here")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 8  # 8 hours

    # Tiempo real (WebSocket)
    # Se puede desactivar sin tocar código: REALTIME_ENABLED=false (el bus deja
    # de leer el outbox y /api/realtime/ticket responde 503).
    realtime_enabled: bool = os.getenv("REALTIME_ENABLED", "true").strip().lower() not in (
        "0", "false", "no", "off",
    )
    # Intervalo del poller del outbox por worker. 500 ms = latencia percibida
    # menor al segundo sin cargar la base (una consulta por worker y ciclo).
    realtime_poll_ms: int = int(os.getenv("REALTIME_POLL_MS", "500"))
    # Vida del ticket de handshake del socket: solo viaja en la URL de
    # conexión, así que debe caducar rápido.
    realtime_ticket_ttl_seconds: int = int(os.getenv("REALTIME_TICKET_TTL", "60"))
    # Revalidación de la sesión (jti) mientras el socket está abierto.
    realtime_session_check_seconds: int = int(os.getenv("REALTIME_SESSION_CHECK", "60"))
    # Eventos conservados en el outbox (los últimos N) para replay acotado.
    realtime_outbox_max_rows: int = int(os.getenv("REALTIME_OUTBOX_MAX_ROWS", "5000"))

    # Aplicar migraciones de Alembic en el arranque de cada worker. En el VPS
    # conviene AUTO_MIGRATE=false: deploy.sh ya ejecuta `alembic upgrade head`
    # y así 8 workers no compiten por migrar al reiniciar.
    auto_migrate: bool = os.getenv("AUTO_MIGRATE", "true").strip().lower() not in (
        "0", "false", "no", "off",
    )

    # Login security (anti fuerza bruta)
    # Intentos fallidos permitidos por IP + identificador dentro de la ventana.
    login_max_attempts: int = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
    # Intentos fallidos permitidos por IP (cubre barridos de identificadores).
    # Un aula completa comparte una sola IP pública (NAT): con un umbral bajo,
    # unos pocos alumnos que se equivoquen dejan bloqueado al colegio entero
    # durante la ventana. 300 permite que una clase completa cometa errores sin
    # bloquear la IP; el límite por IP + identificador (5) sigue siendo la
    # protección real contra fuerza bruta.
    login_max_ip_attempts: int = int(os.getenv("LOGIN_MAX_IP_ATTEMPTS", "300"))
    # Ventana de tiempo en minutos para contar los intentos fallidos.
    login_attempt_window_minutes: int = int(os.getenv("LOGIN_ATTEMPT_WINDOW_MINUTES", "5"))

    class Config:
        env_file = ".env"
        extra = "ignore"  # Ignorar variables de entorno no declaradas

    @property
    def google_api_keys(self) -> list[str]:
        """Claves de Gemini en orden de prioridad, sin las vacías."""
        return [k for k in (self.google_api_key, self.google_api_key_2, self.google_api_key_3) if k]

    @property
    def gemini_model_list(self) -> list[str]:
        """Modelos Gemini en orden de preferencia, sin las entradas vacías."""
        return [
            nombre.strip().removeprefix("models/")
            for nombre in self.gemini_models.split(",")
            if nombre.strip()
        ]


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
