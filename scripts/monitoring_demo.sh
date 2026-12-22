#!/usr/bin/env bash
# ============================================================================
# scripts/monitoring_demo.sh  –  Task 3: server monitoring evidence
#
# Collects standard administration/monitoring command output into a single
# report file used as evidence in the technical report.
#   ./monitoring_demo.sh [output-file]
# ============================================================================
set -uo pipefail

OUT="${1:-monitoring_output.txt}"

{
  echo "============================================================"
  echo " Server monitoring & administration evidence"
  echo " Generated: $(date -u '+%Y-%m-%d %H:%M:%S UTC') on $(hostname)"
  echo "============================================================"

  echo; echo "--- [1] OS & kernel -------------------------------------"
  uname -a
  lsb_release -a 2>/dev/null || cat /etc/os-release

  echo; echo "--- [2] CPU ---------------------------------------------"
  lscpu | grep -E "Model name|^CPU\(s\)|Architecture|Thread|Core" || grep -m5 "model name" /proc/cpuinfo

  echo; echo "--- [3] Memory ------------------------------------------"
  free -h

  echo; echo "--- [4] Disk usage --------------------------------------"
  df -hT -x tmpfs -x devtmpfs

  echo; echo "--- [5] Top processes by memory ------------------------"
  ps aux --sort=-%mem | head -8

  echo; echo "--- [6] Listening ports ---------------------------------"
  ss -tulpn

  echo; echo "--- [7] Firewall status ---------------------------------"
  ufw status verbose 2>/dev/null || echo "ufw not available"

  echo; echo "--- [8] Service status ----------------------------------"
  systemctl status agentic-ai --no-pager 2>/dev/null | head -12 || true
  systemctl status nginx --no-pager 2>/dev/null | head -6 || true

  echo; echo "--- [9] Recent application logs ------------------------"
  journalctl -u agentic-ai -n 15 --no-pager 2>/dev/null || true

  echo; echo "--- [10] Uptime ----------------------------------------"
  uptime
} > "$OUT"

echo "Saved monitoring evidence to: $OUT"
