#!/usr/bin/env bash
# 03-tailscale.sh — Install Tailscale and bring it up as an exit node + subnet router
set -euo pipefail

# These are expected to be set by setup.sh (sourced from .env)
: "${SUBNET_CIDR:?SUBNET_CIDR is not set. Check your .env file.}"

echo "==> [3/4] Installing Tailscale..."
curl -fsSL https://tailscale.com/install.sh | sh

echo "==> [3/4] Starting Tailscale daemon..."
systemctl enable --now tailscaled

echo "==> [3/4] Bringing Tailscale up..."

if [ -n "${TAILSCALE_AUTH_KEY:-}" ]; then
    tailscale up \
        --authkey="$TAILSCALE_AUTH_KEY" \
        --advertise-exit-node \
        --advertise-routes="$SUBNET_CIDR" \
        --accept-dns=false
    echo "==> [3/4] Tailscale authenticated via auth key."
else
    tailscale up \
        --advertise-exit-node \
        --advertise-routes="$SUBNET_CIDR" \
        --accept-dns=false
    echo "==> [3/4] Tailscale is waiting for interactive authentication."
    echo "           Open the URL above in a browser, then re-run setup.sh"
    echo "           or run:  tailscale up --advertise-exit-node --advertise-routes=$SUBNET_CIDR"
fi

echo ""
echo "    IMPORTANT — After setup completes, go to the Tailscale admin console"
echo "    and approve both the exit node and the subnet route:"
echo "    https://login.tailscale.com/admin/machines"
echo ""
echo "==> [3/4] Tailscale setup complete."
