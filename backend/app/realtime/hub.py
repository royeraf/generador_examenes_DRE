"""Registro de conexiones WebSocket de ESTE proceso.

Cada worker de gunicorn tiene su propio ``hub``. El fan-out entre workers se
resuelve con el outbox de la base de datos (``bus.py``): cada worker lee los
eventos nuevos y llama a ``publicar``, que solo alcanza a sus conexiones.

Dos reglas de diseño importantes:

1. El emisor nunca escribe en el socket. Cada conexión tiene su cola y una
   única tarea escritora; si un cliente es lento, se descarta su cola y se le
   cierra con 1013 en vez de frenar el fan-out de todo el worker.
2. Solo la tarea escritora toca ``websocket.send_*``. Los ``pong`` y los acuses
   se encolan, evitando dos escrituras concurrentes sobre el mismo socket.
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field

from fastapi import WebSocket

log = logging.getLogger(__name__)

# Cola por conexión. 200 mensajes es holgado para eventos de aula/examen y
# acota la memoria de cada socket.
MAX_COLA = 200

# Centinelas de control dentro de la cola.
_CERRAR = object()
_DESBORDE = object()


@dataclass(eq=False)
class Conexion:
    ws: WebSocket
    canales: set[str]
    usuario_id: int | None = None
    rol: str | None = None
    sesion_jti: str | None = None
    cola: asyncio.Queue = field(default_factory=lambda: asyncio.Queue(maxsize=MAX_COLA))
    vivo: bool = True
    cierre: tuple[int, str] = (1000, "")

    def enviar(self, mensaje: dict) -> None:
        """Encola un mensaje. No bloquea y nunca lanza."""
        if not self.vivo:
            return
        try:
            self.cola.put_nowait(mensaje)
        except asyncio.QueueFull:
            # Cliente lento: liberar un hueco y pedir el cierre ordenado.
            try:
                self.cola.get_nowait()
            except asyncio.QueueEmpty:
                pass
            try:
                self.cola.put_nowait(_DESBORDE)
            except asyncio.QueueFull:
                pass


class Hub:
    def __init__(self) -> None:
        self._conexiones: set[Conexion] = set()
        self._por_canal: dict[str, set[Conexion]] = {}

    # ── métricas (útiles en /api/realtime/estado y para diagnóstico) ────────
    @property
    def total(self) -> int:
        return len(self._conexiones)

    def canales_activos(self) -> dict[str, int]:
        return {canal: len(conns) for canal, conns in self._por_canal.items() if conns}

    # ── ciclo de vida ───────────────────────────────────────────────────────
    def agregar(self, conn: Conexion) -> None:
        self._conexiones.add(conn)
        for canal in conn.canales:
            self._por_canal.setdefault(canal, set()).add(conn)

    def quitar(self, conn: Conexion) -> None:
        self._conexiones.discard(conn)
        for canal in conn.canales:
            conns = self._por_canal.get(canal)
            if not conns:
                continue
            conns.discard(conn)
            if not conns:
                self._por_canal.pop(canal, None)
        conn.vivo = False

    def agregar_canales(self, conn: Conexion, canales: list[str]) -> list[str]:
        nuevos = [c for c in canales if c not in conn.canales]
        for canal in nuevos:
            conn.canales.add(canal)
            self._por_canal.setdefault(canal, set()).add(conn)
        return nuevos

    def quitar_canal(self, conn: Conexion, canal: str) -> None:
        if canal not in conn.canales:
            return
        conn.canales.discard(canal)
        conns = self._por_canal.get(canal)
        if conns is not None:
            conns.discard(conn)
            if not conns:
                self._por_canal.pop(canal, None)

    # ── entrega ─────────────────────────────────────────────────────────────
    def publicar(self, canal: str, mensaje: dict) -> int:
        conns = self._por_canal.get(canal)
        if not conns:
            return 0
        for conn in tuple(conns):
            conn.enviar(mensaje)
        return len(conns)

    def difundir(self, mensaje: dict) -> int:
        for conn in tuple(self._conexiones):
            conn.enviar(mensaje)
        return len(self._conexiones)

    async def cerrar(self, conn: Conexion, code: int = 1000, motivo: str = "") -> None:
        """Pide el cierre ordenado: lo ejecuta la tarea escritora."""
        if not conn.vivo:
            return
        conn.vivo = False
        conn.cierre = (code, motivo)
        try:
            conn.cola.put_nowait(_CERRAR)
        except asyncio.QueueFull:
            try:
                conn.cola.get_nowait()
                conn.cola.put_nowait(_CERRAR)
            except (asyncio.QueueEmpty, asyncio.QueueFull):
                pass

    async def bombear(self, conn: Conexion) -> None:
        """Tarea escritora: único punto que habla con el socket."""
        while True:
            item = await conn.cola.get()
            if item is _CERRAR:
                code, motivo = conn.cierre
                try:
                    await conn.ws.close(code=code, reason=motivo)
                except Exception:  # el peer ya se fue
                    pass
                return
            if item is _DESBORDE:
                try:
                    await conn.ws.close(code=1013, reason="Cliente lento")
                except Exception:
                    pass
                conn.vivo = False
                return
            try:
                await conn.ws.send_text(
                    json.dumps(item, ensure_ascii=False, separators=(",", ":"))
                )
            except Exception:
                conn.vivo = False
                return


hub = Hub()
