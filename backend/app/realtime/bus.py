"""Poller del outbox: puente entre los procesos de gunicorn.

Cada worker arranca una tarea que lee ``eventos_realtime`` desde su último id
conocido y hace fan-out local. Con eso el evento que publica una request en el
worker 3 llega también a un socket conectado al worker 7.

El coste es una consulta indexada cada ``REALTIME_POLL_MS`` por worker (8
consultas/s con la configuración actual), despreciable frente al tráfico HTTP.
"""

from __future__ import annotations

import asyncio
import json
import logging

from sqlalchemy import delete, func, select

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.models.evento_realtime import EventoRealtime

from .hub import hub

log = logging.getLogger(__name__)

settings = get_settings()

# Filas por ciclo. Si se llena, el bucle vuelve a leer sin esperar.
LOTE = 200


class BusEventos:
    def __init__(self) -> None:
        self._tarea: asyncio.Task | None = None
        self._ultimo_id = 0
        self._tabla_lista = True
        self._ciclos = 0

    @property
    def ultimo_id(self) -> int:
        return self._ultimo_id

    async def iniciar(self) -> None:
        if self._tarea is not None or not settings.realtime_enabled:
            return
        try:
            self._ultimo_id = await self._max_id()
        except Exception:
            # La tabla puede no existir todavía (migración pendiente). El bucle
            # lo reintenta y avanza solo cuando la migración esté aplicada.
            self._tabla_lista = False
            self._ultimo_id = 0
            log.warning("Tiempo real: no se pudo leer eventos_realtime al arrancar")
        self._tarea = asyncio.create_task(self._bucle(), name="realtime-bus")
        log.info("Tiempo real: bus iniciado (último id=%s)", self._ultimo_id)

    async def detener(self) -> None:
        if self._tarea is None:
            return
        self._tarea.cancel()
        try:
            await self._tarea
        except (asyncio.CancelledError, Exception):
            pass
        self._tarea = None

    # ── interno ─────────────────────────────────────────────────────────────
    async def _max_id(self) -> int:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(func.max(EventoRealtime.id)))
            return int(result.scalar() or 0)

    async def _leer(self) -> list[EventoRealtime]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(EventoRealtime)
                .where(EventoRealtime.id > self._ultimo_id)
                .order_by(EventoRealtime.id)
                .limit(LOTE)
            )
            return list(result.scalars().all())

    async def _purgar(self) -> None:
        """Conserva solo los últimos N eventos (replay acotado, tabla pequeña)."""
        if not settings.realtime_outbox_max_rows:
            return
        corte = self._ultimo_id - settings.realtime_outbox_max_rows
        if corte <= 0:
            return
        async with AsyncSessionLocal() as db:
            await db.execute(
                delete(EventoRealtime).where(EventoRealtime.id <= corte)
            )
            await db.commit()

    async def _bucle(self) -> None:
        intervalo = max(0.2, settings.realtime_poll_ms / 1000)
        while True:
            try:
                if not self._tabla_lista:
                    self._ultimo_id = await self._max_id()
                    self._tabla_lista = True

                eventos = await self._leer()
                for evento in eventos:
                    try:
                        data = json.loads(evento.payload)
                    except (TypeError, ValueError):
                        log.warning("Tiempo real: payload inválido en evento %s", evento.id)
                        data = {}
                    hub.publicar(
                        evento.canal,
                        {
                            "v": 1,
                            "t": "event",
                            "id": evento.id,
                            "canal": evento.canal,
                            "tipo": evento.tipo,
                            "data": data,
                        },
                    )
                    self._ultimo_id = evento.id

                # Lote lleno: quedan eventos pendientes, seguir sin dormir.
                if len(eventos) >= LOTE:
                    continue

                self._ciclos += 1
                if self._ciclos % 240 == 0:  # ~2 min con el poll por defecto
                    await self._purgar()

                await asyncio.sleep(intervalo)
            except asyncio.CancelledError:
                raise
            except Exception:
                # Tabla ausente, base caída, etc. No matar la tarea: el canal de
                # tiempo real es accesorio y debe recuperarse solo.
                self._tabla_lista = False
                log.exception("Tiempo real: error en el bus de eventos")
                await asyncio.sleep(5)


bus = BusEventos()
