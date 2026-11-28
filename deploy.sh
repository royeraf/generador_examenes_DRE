#!/bin/bash
# deploy.sh — Deploy completo (frontend + backend) al VPS
# Estructura: ~/sieva/app (repo) + ~/sieva/web (publicado)
# Uso: bash ~/sieva/deploy.sh
#
# Los symlinks ~/sieva_repo -> ~/sieva/app y
# ~/sieva.drehuanuco.gob.pe -> ~/sieva/web mantienen compatibilidad
# con systemd, cPanel y comandos históricos.

# Rutas derivadas de la ubicación real del script (resuelve symlinks),
# para funcionar con cualquier usuario: ~/sieva_repo, ~/sieva/app, etc.
SCRIPT_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
REPO="$(dirname "$SCRIPT_PATH")"
BASE="$(dirname "$REPO")"
WEB="$BASE/web"
FRONTEND="$REPO/frontend"
BACKEND="$REPO/backend"

fail() { echo "Error: $1"; exit 1; }

# Validaciones previas: mensajes claros en lugar de fallar a mitad del deploy
[ -d "$REPO/.git" ] || fail "no encuentro el repositorio git en $REPO"
[ -d "$WEB" ] || fail "no encuentro el directorio web en $WEB"
[ -w "$REPO/.git" ] || fail "sin permisos de escritura en $REPO — ejecuta el deploy como el dueño del repo (drehua5)"
[ -w "$WEB" ] || fail "sin permisos de escritura en $WEB — revisa el dueño/grupo del docroot"
command -v pnpm >/dev/null 2>&1 || fail "pnpm no está instalado para el usuario $(whoami)"

echo ">>> Repositorio: $REPO"
echo ">>> Web:        $WEB"
echo ">>> Pulling latest changes..."
cd "$REPO" && git pull --ff-only || fail "git pull falló"

# ─── Frontend ────────────────────────────────────────────────────────────────
echo ">>> Installing frontend dependencies..."
rm -f "$FRONTEND/pnpm-lock.yaml"
cd "$FRONTEND" && pnpm install || fail "pnpm install falló"

echo ">>> Building frontend..."
cd "$FRONTEND" && pnpm run build || fail "pnpm build falló"

echo ">>> Publishing frontend (sin acumular builds viejos)..."
rsync -a --delete \
  --exclude='.htaccess' \
  --exclude='.well-known/' \
  "$FRONTEND/dist/" "$WEB/" || fail "rsync dist falló"

# ─── Backend ─────────────────────────────────────────────────────────────────
echo ">>> Updating backend dependencies..."
source "$BACKEND/venv/bin/activate"
pip install -r "$BACKEND/requirements.txt" -q

echo ">>> Running database migrations..."
cd "$BACKEND" && alembic upgrade head || fail "alembic upgrade falló"

echo ">>> Restarting backend service..."
sudo systemctl restart lectosistem || fail "No se pudo reiniciar lectosistem"
sleep 2
sudo systemctl is-active lectosistem && echo "Backend activo." || echo "AVISO: revisa con: sudo journalctl -u lectosistem -n 20"

# ─── Nginx cache ─────────────────────────────────────────────────────────────
echo ">>> Limpiando caché de nginx..."
sudo rm -rf /var/nginx/cache/drehua5/* 2>/dev/null || true
curl -sk -A "Mozilla/5.0" "https://sieva.drehuanuco.gob.pe/purge/" > /dev/null && echo "  Nginx purge OK" || true

echo ""
echo "Deploy completado."
