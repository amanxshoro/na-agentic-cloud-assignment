#!/usr/bin/env bash
# ============================================================================
# deploy/security/env_secrets.sh  –  Task 6: secure credential handling
#
# Creates /opt/agentic-ai/.env with 0600 permissions owned by the app user,
# generating strong random values for secrets that are not supplied.
# Secrets stay on the server only – they are NEVER committed to git.
#
#   sudo ./env_secrets.sh [LLM_API_KEY]
# ============================================================================
set -euo pipefail

APP_DIR="/opt/agentic-ai"
APP_USER="agenticapp"
ENV_FILE="${APP_DIR}/.env"
LLM_KEY="${1:-}"

mkdir -p "$APP_DIR"
if ! id "$APP_USER" &>/dev/null; then
  useradd --system --create-home --shell /usr/sbin/nologin "$APP_USER"
fi

SECRET_KEY="$(openssl rand -hex 32)"
PG_PASSWORD="${PG_APP_PASSWORD:-$(openssl rand -hex 16)}"

if [[ ! -f "$ENV_FILE" ]]; then
  umask 077
  cat > "$ENV_FILE" <<EOF
APP_HOST=127.0.0.1
APP_PORT=8000
SECRET_KEY=${SECRET_KEY}
LLM_API_KEY=${LLM_KEY}
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
PG_HOST=127.0.0.1
PG_PORT=5432
PG_DB=agentic_ai_db
PG_USER=agentic_app
PG_PASSWORD=${PG_PASSWORD}
AGENT_MAX_STEPS=6
EOF
  echo "[env] Created ${ENV_FILE}"
else
  echo "[env] ${ENV_FILE} already exists – leaving it untouched"
fi

chown "${APP_USER}:${APP_USER}" "$ENV_FILE"
chmod 600 "$ENV_FILE"

echo "[env] Permissions:"
ls -l "$ENV_FILE"
echo "[env] Remember: database/init_db.sh must use the SAME PG_PASSWORD."
