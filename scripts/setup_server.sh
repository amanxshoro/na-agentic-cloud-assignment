#!/usr/bin/env bash
# ============================================================================
# scripts/setup_server.sh  –  Task 3: Linux Server Administration
#
# Installs packages, creates users, applies permission management and
# installs monitoring helpers.  Safe to re-run.
#   sudo ./setup_server.sh
# ============================================================================
set -euo pipefail

APP_USER="agenticapp"
APP_DIR="/opt/agentic-ai"
DEPLOY_USER="deployer"

echo "=== [1/5] Installing required packages (apt) ==="
apt-get update -y
apt-get install -y \
  nginx python3 python3-venv python3-pip postgresql postgresql-client \
  ufw fail2ban unattended-upgrades htop net-tools curl git acl jq

echo "=== [2/5] User management (Task 3) ==="
id "$APP_USER" &>/dev/null || useradd --create-home --shell /bin/bash "$APP_USER"
id "$DEPLOY_USER" &>/dev/null || useradd --create-home --shell /bin/bash "$DEPLOY_USER"
usermod -aG sudo "$DEPLOY_USER" 2>/dev/null || true
echo "Users:"
getent passwd "$APP_USER" "$DEPLOY_USER"

echo "=== [3/5] Directory & permission management (Task 3) ==="
mkdir -p "${APP_DIR}" /var/log/agentic-ai
chown -R "${APP_USER}:${APP_USER}" "${APP_DIR}" /var/log/agentic-ai
chmod 750 "${APP_DIR}"
# Only the app user may read the directory; deployer gets access via ACL
setfacl -R -m u:"${DEPLOY_USER}":r-x "${APP_DIR}" 2>/dev/null || true
echo "Permissions:"
ls -ld "${APP_DIR}"
getfacl -p "${APP_DIR}" 2>/dev/null | head -8 || true

echo "=== [4/5] Web server (nginx) ==="
nginx -t && systemctl enable --now nginx

echo "=== [5/5] Services enabled ==="
systemctl enable --now fail2ban ufw
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

echo "=== Setup complete. Essential admin commands ==="
echo "  htop / top            – process & CPU/RAM monitoring"
echo "  df -h / du -sh *      – disk usage"
echo "  ss -tulpn             – listening ports"
echo "  journalctl -u agentic-ai -f  – application logs"
echo "  systemctl status agentic-ai  – service status"
