#!/usr/bin/env bash
# ============================================================================
# deploy/deploy.sh  –  one-shot application deployment (Task 4)
#
# Run on the Ubuntu server AFTER infrastructure is up:
#   ./deploy.sh https://github.com/<user>/<repo>.git
#
# Steps: clone repo -> python venv + packages -> .env -> nginx -> systemd
# ============================================================================
set -euo pipefail

REPO_URL="${1:?Usage: deploy.sh <git-repo-url>}"
APP_DIR="/opt/agentic-ai"
APP_USER="agenticapp"
REPO_DIR="${APP_DIR}/repo"

echo "[deploy] Cloning application code..."
if [[ -d "$REPO_DIR/.git" ]]; then
  git -C "$REPO_DIR" pull --ff-only
else
  git clone "$REPO_URL" "$REPO_DIR"
fi
chown -R "${APP_USER}:${APP_USER}" "$REPO_DIR"

echo "[deploy] Creating Python virtual environment (Task 3: Python environment)..."
if [[ ! -d "${APP_DIR}/venv" ]]; then
  sudo -u "$APP_USER" python3 -m venv "${APP_DIR}/venv"
fi
sudo -u "$APP_USER" "${APP_DIR}/venv/bin/pip" install --upgrade pip
sudo -u "$APP_USER" "${APP_DIR}/venv/bin/pip" install -r "${REPO_DIR}/app/requirements.txt"

echo "[deploy] Syncing application files to ${APP_DIR}/app..."
mkdir -p "${APP_DIR}/app"
cp -r "${REPO_DIR}/app/." "${APP_DIR}/app/"
chown -R "${APP_USER}:${APP_USER}" "${APP_DIR}/app"

echo "[deploy] Configuring environment file (secrets stay server-side)..."
bash "${REPO_DIR}/deploy/security/env_secrets.sh" || true

echo "[deploy] Installing systemd service..."
cp "${REPO_DIR}/deploy/systemd/agentic-ai.service" /etc/systemd/system/
mkdir -p /var/log/agentic-ai
chown "${APP_USER}:${APP_USER}" /var/log/agentic-ai
systemctl daemon-reload
systemctl enable agentic-ai

echo "[deploy] Configuring nginx reverse proxy (Task 3)..."
cp "${REPO_DIR}/deploy/nginx/agentic-ai.conf" /etc/nginx/sites-available/agentic-ai
ln -sf /etc/nginx/sites-available/agentic-ai /etc/nginx/sites-enabled/agentic-ai
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

echo "[deploy] Applying firewall rules (Task 2/6)..."
bash "${REPO_DIR}/deploy/firewall/ufw_rules.sh" || true

echo "[deploy] Restarting application..."
systemctl restart agentic-ai
sleep 3

echo "[deploy] Health check:"
curl -fsS http://127.0.0.1:8000/api/health && echo
echo "[deploy] Done. Public URL: http://$(curl -fsS http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || echo '<public-ip>')/"
