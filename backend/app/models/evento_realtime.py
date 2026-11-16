"""Outbox de eventos para el canal de tiempo real (WebSocket).

Producción corre con varios workers de gunicorn y cada uno tiene su propio
registro de conexiones en memoria, así que un evento publicado dentro de una
request no puede entregarse directamente a los sockets de los demás procesos.
La solución sin dependencias extra es esta tabla: el productor inserta la fila
en la misma transacción que el cambio de negocio y cada worker la lee con su
propio poller (``app/realtime/bus.py``) para hacer fan-out local.

Ventajas frente a publicar en memoria:
- El evento solo existe si la transacción confirma (no hay eventos fantasma).
- Sobrevive reinicios y permite replay acotado por ``id``.
- Funciona igual con 1 u 8 workers y con una base SQLite, MySQL o PostgreSQL.
"""

from datetime import datetime, timezone

from sqlalchemy import BigInteger, Column, DateTime, Index, Integer, String, Text

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EventoRealtime(Base):
    __tablename__ = "eventos_realtime"

    # BIGINT en MySQL/PostgreSQL; en SQLite debe ser INTEGER para ser rowid y
    # autoincrementar (BIGINT PRIMARY KEY no autoincrementa en SQLite).
    id = Column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )

    # Canal lógico: "user:42", "asignacion:9", "monitoreo", "ie:7".
    canal = Column(String(80), nullable=False, index=True)

    # Tipo de evento para el cliente: "intento.iniciado", "intento.finalizado".
    tipo = Column(String(60), nullable=False)

    # Carga útil ya serializada (JSON compacto). Se guarda como texto para no
    # depender del tipo JSON nativo de cada motor.
    payload = Column(Text, nullable=False)

    creado_en = Column(DateTime(timezone=True), default=_utcnow, nullable=False, index=True)

    __table_args__ = (
        # Lectura del poller: WHERE id > ? ORDER BY id. El índice por canal
        # cubre el filtrado opcional por canal en consultas de diagnóstico.
        Index("ix_eventos_realtime_canal_id", "canal", "id"),
    )

    def __repr__(self) -> str:  # pragma: no cover - depuración
        return f"<EventoRealtime {self.id} {self.canal} {self.tipo}>"
