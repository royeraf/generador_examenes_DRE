#!/usr/bin/env python3
"""Inserta los bloques `location` de SIEVA en el server{} 443 del vhost.

Idempotente: si un bloque ya está, no lo duplica. Lo ejecutan dos cosas:

- ``vps_p0_concurrencia.sh`` (bloque `/api/` directo a gunicorn).
- ``vps_ws_nginx.sh`` (bloque `/api/realtime/ws` con upgrade WebSocket).
- El watchdog ``sieva-api-direct.timer`` cada 30 s, porque ngxconf regenera el
  vhost y borra los `location` personalizados.

Los dos bloques viven en el mismo script a propósito: si el watchdog solo
restaurara `/api/`, los WebSockets dejarían de conectar ~30 s después de cada
regeneración del vhost, de forma intermitente y difícil de diagnosticar.

Uso:  python3 sieva_api_direct.py /etc/nginx/vhosts/drehua5__sieva_drehuanuco_gob_pe.conf
Salida: 0 si no había nada que hacer o si insertó; != 0 si no encontró el server.
"""
import re
import sys

# ── Bloques ────────────────────────────────────────────────────────────────
# `/api/` va directo a gunicorn: sin Apache, sin caché y sin proxy_cache_lock.
BLOQUE_API = """    # P0-concurrencia: /api va directo a gunicorn, sin Apache ni cache de nginx.
    # Evita el proxy_cache_lock (serializaba peticiones a la misma URL) y el
    # salto nginx -> Apache -> gunicorn (TLS nuevo por request, sin keepalive).
    location ^~ /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache off;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
        proxy_connect_timeout 10s;
        client_max_body_size 15m;
    }
"""

# WebSocket: necesita `Connection: upgrade` (el bloque /api/ manda Connection "")
# y un read_timeout largo, porque la conexión dura toda la clase.
BLOQUE_WS = """
    # Tiempo real: /api/realtime/ws es WebSocket. Debe ir antes del bloque
    # ^~ /api/ (gana el prefijo más largo) porque el handshake necesita
    # Upgrade/Connection y un timeout de lectura largo.
    location ^~ /api/realtime/ws {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
        proxy_connect_timeout 10s;
    }
"""

# (marca para detectar si ya existe, bloque)
BLOQUES = [
    (re.compile(r"location\s+\^~\s+/api/\s*\{"), BLOQUE_API),
    (re.compile(r"location\s+\^~\s+/api/realtime/ws\s*\{"), BLOQUE_WS),
]


def main(path: str) -> int:
    with open(path, encoding="utf-8") as fh:
        lines = fh.readlines()

    inicio = None
    for i, linea in enumerate(lines):
        if re.match(r"\s*listen\s+[0-9.]+:443\s+ssl\s*;", linea):
            for j in range(i, min(i + 15, len(lines))):
                if re.match(r"\s*server_name\s", lines[j]) and "sieva.drehuanuco.gob.pe" in lines[j]:
                    inicio = i
                    break
        if inicio is not None:
            break

    if inicio is None:
        print("No se encontró el server{} 443 de sieva.drehuanuco.gob.pe", file=sys.stderr)
        return 1

    destino = None
    for k in range(inicio, len(lines)):
        if re.match(r"\s*location\s", lines[k]):
            destino = k
            break
        if re.match(r"\s*server\s*\{", lines[k]) and k != inicio:
            break

    if destino is None:
        print("No se encontró un location dentro del server{} 443", file=sys.stderr)
        return 1

    existentes = "".join(lines)
    faltantes = [bloque for patron, bloque in BLOQUES if not patron.search(existentes)]
    if not faltantes:
        return 0

    lines[destino:destino] = ["".join(faltantes) + "\n"]

    with open(path, "w", encoding="utf-8") as fh:
        fh.writelines(lines)
    print("insertados %d bloque(s) antes de la línea %d" % (len(faltantes), destino + 1))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("uso: sieva_api_direct.py <vhost.conf>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
