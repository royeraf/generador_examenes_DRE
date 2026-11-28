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

# Entorno no interactivo (ssh 'bash deploy.sh'): cargar nvm y pnpm del usuario
# a mano, porque .bashrc/.bash_profile no se leen en ese caso.
export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
# shellcheck disable=SC1091
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh" >/dev/null 2>&1
export PNPM_HOME="${PNPM_HOME:-$HOME/.local/share/pnpm}"
[ -d "$PNPM_HOME/bin" ] && export PATH="$PNPM_HOME/bin:$PATH"

fail() { echo "Error: $1"; exit 1; }

# Archivos publicados legibles por nginx aunque el umask del usuario sea 077
umask 022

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
# Sin -a: el docroot pertenece a drehua5 y rsync no puede cambiar
# grupo/propietario ni fechas de directorios desde otro usuario.
# Los assets viejos se protegen porque nginx puede seguir sirviendo un
# index.html cacheado (TTL 4 h) que los referencia.
rsync -rlD --delete --no-perms --filter='protect /assets/***' \
  --exclude='.htaccess' \
  --exclude='.well-known/' \
  "$FRONTEND/dist/" "$WEB/" || fail "rsync dist falló"

# Poda de builds antiguos (más de 1 día) para no acumular archivos
find "$WEB/assets" -type f -mtime +1 -delete 2>/dev/null || true

# ─── Backend ─────────────────────────────────────────────────────────────────
echo ">>> Updating backend dependencies..."
source "$BACKEND/venv/bin/activate"
pip install -r "$BACKEND/requirements.txt" -q

echo ">>> Running database migrations..."
cd "$BACKEND" && alembic upgrade head || fail "alembic upgrade falló"

echo ">>> Restarting backend service..."
if sudo -n systemctl restart lectosistem 2>/dev/null; then
  sleep 2
  RESTART_OK=1
  sudo -n systemctl is-active lectosistem >/dev/null 2>&1 \
    && echo "Backend activo." \
    || echo "AVISO: revisa con: sudo journalctl -u lectosistem -n 20"
else
  RESTART_OK=0
  echo "AVISO: no se pudo reiniciar lectosistem sin contraseña."
  echo "       El frontend ya quedó publicado; para cargar cambios de backend ejecuta:"
  echo "       sudo systemctl restart lectosistem"
fi

# ─── Nginx cache ─────────────────────────────────────────────────────────────
echo ">>> Limpiando caché de nginx..."
sudo -n find /var/nginx/cache/drehua5 -type f -delete 2>/dev/null || true
curl -sk -A "Mozilla/5.0" "https://sieva.drehuanuco.gob.pe/purge/" > /dev/null && echo "  Nginx purge OK" || true

echo ""
if [ "${RESTART_OK:-0}" = "1" ]; then
  echo "Deploy completado."
else
  echo "Deploy completado (backend pendiente de reinicio)."
fi
