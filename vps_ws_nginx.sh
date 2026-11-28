#!/bin/bash
# vps_ws_nginx.sh — Habilita el canal de tiempo real (WebSocket) en nginx.
#
#   sudo bash ~/sieva_repo/vps_ws_nginx.sh
#
# Qué hace:
#   1. Instala el patcher canónico (deploy/sieva_api_direct.py), que restaura
#      los bloques `location ^~ /api/` y `location ^~ /api/realtime/ws`.
#   2. Aplica el/los bloque(s) que falten al vhost, con backup y rollback si
#      `nginx -t` falla.
#   3. Sube LimitNOFILE del unit de gunicorn (cada WebSocket consume un fd por
#      worker).
#   4. Verifica que el handshake devuelva 101 a través de nginx.
#
# Por qué un location propio: el bloque `^~ /api/` manda `Connection: ""` para
# desactivar el keepalive hacia Apache/gunicorn. Eso destruye el upgrade del
# WebSocket, y el navegador recibe 403 en el handshake. El bloque de WS manda
# `Connection: "upgrade"` y un `proxy_read_timeout` de una hora (el de /api es
# de 300 s y cortaría la conexión a los 5 minutos).
#
# Idempotente. Se puede ejecutar las veces que haga falta.

set -euo pipefail

DOMINIO="sieva.drehuanuco.gob.pe"
VHOST="/etc/nginx/vhosts/drehua5__sieva_drehuanuco_gob_pe.conf"
UNIT="/etc/systemd/system/lectosistem.service"
PATCHER="/usr/local/sbin/sieva-api-direct.py"
WATCHDOG="/usr/local/sbin/sieva-api-direct.sh"
BACKUP_DIR="/var/backups/sieva"
TS="$(date +%Y%m%d_%H%M%S)"
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"

info() { echo ""; echo ">>> $1"; }
ok()   { echo "    OK: $1"; }
warn() { echo "    AVISO: $1"; }
fail() { echo "    ERROR: $1" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || fail "Ejecuta con sudo: sudo bash $0"
[ -f "$VHOST" ] || fail "No existe $VHOST"
mkdir -p "$BACKUP_DIR"

# ─── 1. Patcher canónico ────────────────────────────────────────────────────
info "1/4 patcher — deploy/sieva_api_direct.py → $PATCHER"
[ -f "$REPO_DIR/deploy/sieva_api_direct.py" ] || fail "Falta $REPO_DIR/deploy/sieva_api_direct.py"
install -m 750 "$REPO_DIR/deploy/sieva_api_direct.py" "$PATCHER"

# Prueba REAL de runtime, no solo de sintaxis: el patcher lo ejecuta el python3
# del sistema (3.6 en cPanel) y una anotación moderna lo hace morir al importar,
# dejando al watchdog sin restaurar los bloques.
TMP_VHOST="$(mktemp)"
cp -a "$VHOST" "$TMP_VHOST"
if ! python3 "$PATCHER" "$TMP_VHOST" >/dev/null 2>/tmp/patcher_ws.err; then
    cat /tmp/patcher_ws.err >&2
    rm -f "$TMP_VHOST"
    fail "el patcher falla en runtime con $(python3 -V 2>&1)"
fi
rm -f "$TMP_VHOST"
ok "patcher instalado y probado en runtime ($(python3 -V 2>&1))"

# ─── 2. Vhost ───────────────────────────────────────────────────────────────
info "2/4 nginx — bloques /api/ y /api/realtime/ws"
TIENE_API=$(grep -cE 'location[[:space:]]+\^~[[:space:]]+/api/[[:space:]]*\{' "$VHOST" || true)
TIENE_WS=$(grep -cE 'location[[:space:]]+\^~[[:space:]]+/api/realtime/ws[[:space:]]*\{' "$VHOST" || true)
TIENE_UPGRADE=$(grep -c "proxy_pass_header Upgrade" "$VHOST" || true)

if [ "$TIENE_API" -gt 0 ] && [ "$TIENE_WS" -gt 0 ] && [ "$TIENE_UPGRADE" -gt 0 ]; then
    ok "ambos bloques ya presentes (sin cambios)"
else
    cp -a "$VHOST" "$BACKUP_DIR/vhost.ws.$TS"
    python3 "$PATCHER" "$VHOST" || { cp -a "$BACKUP_DIR/vhost.ws.$TS" "$VHOST"; fail "el patcher falló"; }
    ok "bloques aplicados (backup: $BACKUP_DIR/vhost.ws.$TS)"

    if ! nginx -t 2>/tmp/nginx_t_ws.err; then
        cat /tmp/nginx_t_ws.err >&2
        cp -a "$BACKUP_DIR/vhost.ws.$TS" "$VHOST"
        fail "nginx -t falló; vhost restaurado"
    fi
    systemctl reload nginx
    ok "nginx -t correcto y recargado"
    # El reload es asíncrono: el master arranca workers nuevos y los viejos
    # terminan de atender. Verificar de inmediato puede pegarle a un worker con
    # la configuración anterior (falso negativo).
    sleep 2
fi

# ─── 3. Watchdog y límites ──────────────────────────────────────────────────
info "3/4 systemd — LimitNOFILE para gunicorn"
if [ -f "$UNIT" ]; then
    if grep -q "^LimitNOFILE=" "$UNIT"; then
        ok "LimitNOFILE ya definido: $(grep '^LimitNOFILE=' "$UNIT")"
    else
        cp -a "$UNIT" "$BACKUP_DIR/unit.ws.$TS"
        sed -i "/^\[Service\]/a LimitNOFILE=65535" "$UNIT"
        systemctl daemon-reload
        ok "LimitNOFILE=65535 añadido (se aplica en el próximo restart)"
    fi
else
    warn "no existe $UNIT"
fi

if [ -x "$WATCHDOG" ]; then
    ok "watchdog presente: restaura los dos bloques si ngxconf regenera el vhost"
else
    warn "sin watchdog; ejecuta también vps_p0_concurrencia.sh para instalarlo"
fi

# ─── 4. Verificación ────────────────────────────────────────────────────────
info "4/4 verificación"

echo "    bloque /api/  en el vhost: $(grep -cE 'location[[:space:]]+\^~[[:space:]]+/api/[[:space:]]*\{' "$VHOST" || true)"
echo "    bloque ws     en el vhost: $(grep -cE 'location[[:space:]]+\^~[[:space:]]+/api/realtime/ws[[:space:]]*\{' "$VHOST" || true)"
echo "    worker_connections:        $(nginx -T 2>/dev/null | grep -m1 -E '^\s*worker_connections' | tr -s ' ' || echo 'n/a')"
echo "    procesos gunicorn:         $(pgrep -c -f 'bin/gunicorn' 2>/dev/null || echo '?')"

CODIGO=""
HANDSHAKE_OK=0
for intento in 1 2 3 4 5; do
    RESPUESTA=$(curl -sk --http1.1 -A "Mozilla/5.0" --max-time 10 -D - -o /dev/null \
        -H "Connection: Upgrade" \
        -H "Upgrade: websocket" \
        -H "Sec-WebSocket-Version: 13" \
        -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" \
        "https://$DOMINIO/api/realtime/ws" || true)
    CODIGO=$(printf '%s' "$RESPUESTA" | head -1 | awk '{print $2}')
    if [ "$CODIGO" = "101" ] && printf '%s' "$RESPUESTA" | grep -qi "^upgrade: *websocket"; then
        HANDSHAKE_OK=1
        break
    fi
    sleep 1
done

if [ "$HANDSHAKE_OK" -eq 1 ]; then
    ok "handshake WebSocket por nginx: HTTP 101 con Upgrade: websocket"
elif [ "$CODIGO" = "101" ]; then
    fail "101 sin cabecera 'Upgrade: websocket': nginx.conf oculta Upgrade (proxy_hide_header)."
elif [ "$CODIGO" = "403" ]; then
    fail "handshake 403: el vhost está mandando Connection vacío. Revisa el bloque ws y recarga nginx."
elif [ "$CODIGO" = "404" ]; then
    warn "handshake 404: nginx está sirviendo la petición como HTTP normal."
    warn "Suele ser curl negociando HTTP/2 (prohibido por HTTP/2). Repite con --http1.1."
else
    warn "handshake devolvió HTTP ${CODIGO:-?} (101 esperado). Revisa: nginx -T | grep -A12 realtime/ws"
fi

echo ""
echo "Listo. Si cambiaste el unit, aplica el reinicio cuando puedas:"
echo "    sudo systemctl restart lectosistem   # corta los sockets; el frontend reconecta solo"
echo ""
echo "Log del watchdog: /var/log/sieva-api-direct.log"
