#!/usr/bin/env bash
# setup.sh — Bootstrap the LXC network control container
# Installs: system deps → IP forwarding → Tailscale → Pi-hole
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/.env"
ENV_EXAMPLE="$SCRIPT_DIR/.env.example"

# ── Root check ────────────────────────────────────────────────────────────────
if [ "$(id -u)" -ne 0 ]; then
    echo "ERROR: This script must be run as root."
    echo "       Try: sudo bash setup.sh"
    exit 1
fi

# ── .env bootstrap ───────────────────────────────────────────────────────────
if [ ! -f "$ENV_FILE" ]; then
    cp "$ENV_EXAMPLE" "$ENV_FILE"
    echo ""
    echo "  .env file created from .env.example."
    echo "  Please edit it before running setup again:"
    echo ""
    echo "    nano $ENV_FILE"
    echo "    bash $0"
    echo ""
    exit 0
fi

# Validate that the user actually edited the defaults
if grep -q "^PIHOLE_PASSWORD=changeme" "$ENV_FILE"; then
    echo "ERROR: PIHOLE_PASSWORD is still set to 'changeme'."
    echo "       Edit $ENV_FILE and set a real password."
    exit 1
fi

# Source configuration
# shellcheck source=.env
set -o allexport
source "$ENV_FILE"
set +o allexport

# ── Run setup steps ───────────────────────────────────────────────────────────
echo ""
echo "============================================"
echo "  LXC Network Control Setup"
echo "  Subnet : $SUBNET_CIDR"
echo "============================================"
echo ""

bash "$SCRIPT_DIR/scripts/01-system.sh"
bash "$SCRIPT_DIR/scripts/02-ip-forward.sh"
bash "$SCRIPT_DIR/scripts/03-tailscale.sh"
bash "$SCRIPT_DIR/scripts/04-pihole.sh"

# ── Final summary ─────────────────────────────────────────────────────────────
CONTAINER_IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{print $7; exit}')

echo ""
echo "============================================"
echo "  Setup Complete!"
echo "============================================"
echo ""
echo "  Tailscale status : $(tailscale status --json 2>/dev/null | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("BackendState","unknown"))' 2>/dev/null || echo 'run: tailscale status')"
echo "  Pi-hole admin    : http://$CONTAINER_IP/admin"
echo ""
echo "  Required manual steps:"
echo "  1. Approve exit node + subnet route in Tailscale admin:"
echo "     https://login.tailscale.com/admin/machines"
echo ""
echo "  2. Set Pi-hole as your Tailscale DNS nameserver:"
echo "     https://login.tailscale.com/admin/dns"
echo "     -> Add nameserver: $CONTAINER_IP"
echo "     -> Enable 'Override local DNS'"
echo ""
echo "  3. On your phone: connect to Tailscale, select this"
echo "     machine as exit node. Enjoy ad-free cellular browsing!"
echo ""
