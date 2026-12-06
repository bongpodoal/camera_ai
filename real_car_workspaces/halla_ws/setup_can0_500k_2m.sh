#!/usr/bin/env bash
set -euo pipefail
IFACE="${1:-can0}"
if [[ "$EUID" -ne 0 ]]; then
  echo "Please run: sudo bash $0 ${IFACE}" >&2
  exit 1
fi
ip link show "$IFACE" >/dev/null
ip link set "$IFACE" down
ip link set "$IFACE" type can bitrate 500000 dbitrate 2000000 fd on restart-ms 100
ip link set "$IFACE" up
ip -details link show "$IFACE"
