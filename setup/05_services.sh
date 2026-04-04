#!/usr/bin/env bash
# setup/05_services.sh — Install and enable systemd services
set -euo pipefail

log() { echo -e "\n\033[1;32m==>\033[0m $*"; }

ACTUAL_USER="${SUDO_USER:-pi}"
USER_HOME=$(getent passwd "$ACTUAL_USER" | cut -d: -f6)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
SYSTEMD_SRC="$REPO_DIR/systemd"

log "Installing systemd service files"

# Replace __USER__ and __REPO_DIR__ placeholders in service files
for SERVICE_TEMPLATE in "$SYSTEMD_SRC"/*.service; do
    SERVICE_NAME=$(basename "$SERVICE_TEMPLATE")
    DEST="/etc/systemd/system/$SERVICE_NAME"

    sed \
        -e "s|__USER__|$ACTUAL_USER|g" \
        -e "s|__HOME__|$USER_HOME|g" \
        -e "s|__REPO_DIR__|$REPO_DIR|g" \
        "$SERVICE_TEMPLATE" | sudo tee "$DEST" > /dev/null

    log "Installed $DEST"
done

log "Reloading systemd daemon"
sudo systemctl daemon-reload

log "Enabling services (start on boot)"
sudo systemctl enable allmha.service
sudo systemctl enable overlay.service
# kodi.service is NOT enabled here — Kodi starts via openbox autostart
# This ensures it only runs in the X11 session context
# (enabling kodi.service as a system service would run it headless)

log "Services installed:"
log "  allmha.service  — AI bridge (main.py) on port 8080"
log "  overlay.service — OpenClaw Display API on port 7777"
log ""
log "To start services now (without reboot):"
log "  sudo systemctl start allmha"
log "  sudo systemctl start overlay"
log ""
log "To check service status:"
log "  sudo systemctl status allmha"
log "  sudo systemctl status overlay"
log "  journalctl -u overlay -f"
