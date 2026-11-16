"""Base de tiempo real de SIEVA (WebSocket + outbox).

Puntos de entrada:

- ``hub``  — conexiones de este proceso.
- ``bus``  — poller del outbox que alimenta el hub (uno por worker).
- ``publicar`` / ``publicar_asignacion`` — emisión desde las rutas.
- ``canal_asignacion`` / ``canal_usuario`` — nombres de canal.

Ver ``docs/TIEMPO_REAL.md`` para el despliegue en el VPS.
"""

from app.realtime.bus import bus
from app.realtime.canales import (
    canal_asignacion,
    canal_usuario,
    canales_autorizados,
    puede_ver_asignacion,
    rol_autorizado,
)
from app.realtime.events import publicar, publicar_asignacion
from app.realtime.hub import Conexion, hub

__all__ = [
    "bus",
    "hub",
    "Conexion",
    "publicar",
    "publicar_asignacion",
    "canal_asignacion",
    "canal_usuario",
    "canales_autorizados",
    "puede_ver_asignacion",
    "rol_autorizado",
]
