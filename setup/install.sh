#!/usr/bin/env bash
# setup/install.sh — Master installer for the Pi TV Box + OpenClaw overlay
# Run as: bash setup/install.sh
# Requires: Raspberry Pi 4, Raspberry Pi OS Bookworm, sudo access

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"

log() { echo -e "\n\033[1;32m==>\033[0m $*"; }
warn() { echo -e "\033[1;33mWARN:\033[0m $*"; }
die() { echo -e "\033[1;31mERROR:\033[0m $*" >&2; exit 1; }

# Verify we're on a Pi
if ! grep -qi "raspberry" /proc/cpuinfo 2>/dev/null && [[ "${FORCE_INSTALL:-}" != "1" ]]; then
    warn "Not detected as a Raspberry Pi. Set FORCE_INSTALL=1 to override."
    exit 1
fi

log "Starting Pi TV Box + OpenClaw Overlay installation"
log "Repository: $REPO_DIR"

bash "$SCRIPT_DIR/01_system.sh"
bash "$SCRIPT_DIR/02_kodi.sh"
bash "$SCRIPT_DIR/03_kodi_addons.sh"
bash "$SCRIPT_DIR/04_overlay.sh"
bash "$SCRIPT_DIR/05_services.sh"

log "Installation complete!"
echo ""
echo "  Next steps:"
echo "  1. Reboot: sudo reboot"
echo "  2. After reboot, Kodi starts automatically"
echo "  3. In Kodi, configure:"
echo "     - Jellyfin: Add-ons > My Add-ons > Video > Jellyfin → enter server URL"
echo "     - Netflix:  Add-ons > My Add-ons > Video > Netflix → sign in"
echo "     - IPTV:     TV > Channels should populate automatically"
echo "  4. For SlyGuy AU add-ons: see kodi/addons/addon_configs/aussie_streaming/README.md"
echo "  5. Overlay API runs at http://$(hostname -I | awk '{print $1}'):7777"
echo "     API docs: http://$(hostname -I | awk '{print $1}'):7777/docs"
echo ""
