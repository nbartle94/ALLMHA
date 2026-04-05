#!/usr/bin/env bash
# 02-ip-forward.sh — Enable IPv4 (and IPv6) forwarding required for Tailscale routing
set -euo pipefail

SYSCTL_FILE="/etc/sysctl.d/99-tailscale.conf"

echo "==> [2/4] Enabling IP forwarding..."

cat > "$SYSCTL_FILE" <<'EOF'
# Required for Tailscale exit node and subnet routing
net.ipv4.ip_forward = 1
net.ipv6.conf.all.forwarding = 1
EOF

sysctl -p "$SYSCTL_FILE"

echo "==> [2/4] IP forwarding enabled."
