#!/usr/bin/env bash
# ============================================================================
# deploy/security/ssh_hardening.sh  –  Task 6: SSH key-based authentication
#
# Disables password login and root login, keeps public-key auth only.
# Apply AFTER your public key is installed in ~/.ssh/authorized_keys!
#
#   sudo ./ssh_hardening.sh
# ============================================================================
set -euo pipefail

CONF_DIR="/etc/ssh/sshd_config.d"
CONF="${CONF_DIR}/60-agentic-hardening.conf"

echo "[ssh] Checking that a public key exists for at least one user..."
if ! grep -Rqs "^ssh-\(ed25519\|rsa\) \|^ecdsa-" /home/*/.ssh/authorized_keys /root/.ssh/authorized_keys 2>/dev/null; then
  echo "[ssh] ERROR: no authorized_keys found. Install your key first:"
  echo "        mkdir -p ~/.ssh && chmod 700 ~/.ssh"
  echo "        echo '<your_public_key>' >> ~/.ssh/authorized_keys"
  echo "        chmod 600 ~/.ssh/authorized_keys"
  exit 1
fi

mkdir -p "$CONF_DIR"
cat > "$CONF" <<'EOF'
# Key-based authentication only (assignment Task 6)
PubkeyAuthentication yes
PasswordAuthentication no
PermitRootLogin no
PermitEmptyPasswords no
MaxAuthTries 3
LoginGraceTime 30
X11Forwarding no
AllowAgentForwarding no
EOF
chmod 644 "$CONF"

echo "[ssh] Validating configuration..."
sshd -t

echo "[ssh] Restarting sshd..."
systemctl restart ssh

echo "[ssh] Effective settings:"
sshd -T | grep -Ei "pubkeyauthentication|passwordauthentication|permitrootlogin|maxauthtries"
echo "[ssh] Hardening applied."
