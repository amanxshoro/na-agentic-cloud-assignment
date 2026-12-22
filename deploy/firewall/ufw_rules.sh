#!/usr/bin/env bash
# ============================================================================
# deploy/firewall/ufw_rules.sh  –  Task 2 & Task 6: firewall / security groups
#
# Host firewall (ufw) policy:
#   * default deny incoming / allow outgoing
#   * allow 22/tcp  (SSH – optionally restricted to admin IP)
#   * allow 80/tcp  (HTTP via nginx)
#   * allow 443/tcp (HTTPS)
#   * application port 8000 NOT open – reachable only on 127.0.0.1
#
# Usage:
#   sudo ./ufw_rules.sh                 # allow SSH from anywhere
#   sudo ./ufw_rules.sh 203.0.113.7     # allow SSH from one admin IP only
# ============================================================================
set -euo pipefail

ADMIN_IP="${1:-}"

echo "[ufw] Setting default policies..."
ufw default deny incoming
ufw default allow outgoing

echo "[ufw] Allowing web + SSH ports..."
ufw allow 80/tcp  comment 'HTTP'
ufw allow 443/tcp comment 'HTTPS'

if [[ -n "$ADMIN_IP" ]]; then
  echo "[ufw] Restricting SSH to ${ADMIN_IP}"
  ufw deny 22/tcp
  ufw allow from "$ADMIN_IP" to any port 22 proto tcp comment 'SSH admin'
else
  ufw allow 22/tcp comment 'SSH'
fi

echo "[ufw] Enabling firewall..."
ufw --force enable

echo "[ufw] Status:"
ufw status verbose
