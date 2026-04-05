#!/usr/bin/env bash
# 04-pihole.sh — Non-interactive Pi-hole install with Cloudflare upstream DNS
set -euo pipefail

# Expected to be set by setup.sh (sourced from .env)
: "${PIHOLE_PASSWORD:?PIHOLE_PASSWORD is not set. Check your .env file.}"

PIHOLE_CONF_DIR="/etc/pihole"
SETUPVARS="$PIHOLE_CONF_DIR/setupVars.conf"

echo "==> [4/4] Preparing Pi-hole configuration..."

mkdir -p "$PIHOLE_CONF_DIR"

# Detect the container's primary IP address
CONTAINER_IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{print $7; exit}')
if [ -z "$CONTAINER_IP" ]; then
    echo "ERROR: Could not detect container IP. Is networking up?"
    exit 1
fi

# Detect primary network interface
IFACE=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{print $5; exit}')
if [ -z "$IFACE" ]; then
    IFACE="eth0"
fi

echo "    Container IP : $CONTAINER_IP"
echo "    Interface    : $IFACE"

# Write the non-interactive config for the Pi-hole installer
cat > "$SETUPVARS" <<EOF
PIHOLE_INTERFACE=$IFACE
IPV4_ADDRESS=$CONTAINER_IP/24
IPV6_ADDRESS=
PIHOLE_DNS_1=1.1.1.1
PIHOLE_DNS_2=1.0.0.1
QUERY_LOGGING=true
INSTALL_WEB_SERVER=true
INSTALL_WEB_INTERFACE=true
LIGHTTPD_ENABLED=true
CACHE_SIZE=10000
DNS_FQDN_REQUIRED=true
DNS_BOGUS_PRIV=true
DNSMASQ_LISTENING=local
WEBPASSWORD=$(echo -n "$PIHOLE_PASSWORD" | sha256sum | awk '{print $1}' | tr -d '\n' | sha256sum | awk '{print $1}')
BLOCKING_ENABLED=true
EOF

echo "==> [4/4] Running Pi-hole installer (unattended)..."
curl -sSL https://install.pi-hole.net | bash /dev/stdin --unattended

echo ""
echo "==> [4/4] Pi-hole installed successfully."
echo ""
echo "    Pi-hole admin UI : http://$CONTAINER_IP/admin"
echo "    Password         : (as set in your .env PIHOLE_PASSWORD)"
echo ""
echo "    NEXT STEP — Set this IP as your Tailscale Global Nameserver:"
echo "    https://login.tailscale.com/admin/dns"
echo "    Add nameserver: $CONTAINER_IP"
echo "    Enable 'Override local DNS'"
echo ""
