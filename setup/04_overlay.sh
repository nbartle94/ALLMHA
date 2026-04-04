#!/usr/bin/env bash
# setup/04_overlay.sh — Create Python venv and install overlay dependencies
set -euo pipefail

log() { echo -e "\n\033[1;32m==>\033[0m $*"; }
warn() { echo -e "\033[1;33mWARN:\033[0m $*"; }

ACTUAL_USER="${SUDO_USER:-pi}"
USER_HOME=$(getent passwd "$ACTUAL_USER" | cut -d: -f6)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$REPO_DIR/venv"

log "Creating Python virtual environment at $VENV_DIR"
sudo -u "$ACTUAL_USER" python3 -m venv "$VENV_DIR"

log "Installing Python dependencies"
# Upgrade pip first
sudo -u "$ACTUAL_USER" "$VENV_DIR/bin/pip" install --upgrade pip

# Install all requirements
sudo -u "$ACTUAL_USER" "$VENV_DIR/bin/pip" install -r "$REPO_DIR/requirements.txt"

# Verify pygame installed correctly (needs SDL2)
log "Verifying pygame SDL2 support"
sudo -u "$ACTUAL_USER" "$VENV_DIR/bin/python" -c "
import pygame
print(f'pygame {pygame.__version__} installed OK')
info = pygame.display.Info()
" || warn "pygame check failed — SDL2 may not be installed correctly. Run: sudo apt install libsdl2-dev"

# Verify pypdfium2
log "Verifying pypdfium2 (PDF rendering)"
sudo -u "$ACTUAL_USER" "$VENV_DIR/bin/python" -c "
import pypdfium2
print(f'pypdfium2 {pypdfium2.__version__} installed OK')
" || warn "pypdfium2 install failed — try: pip install pypdfium2 --only-binary=:all:"

# Verify av (PyAV for camera streams)
log "Verifying PyAV (camera stream decoding)"
sudo -u "$ACTUAL_USER" "$VENV_DIR/bin/python" -c "
import av
print(f'PyAV {av.__version__} installed OK')
" || warn "PyAV install failed — ensure ffmpeg is installed: sudo apt install ffmpeg"

log "Setting correct ownership on venv"
chown -R "$ACTUAL_USER:$ACTUAL_USER" "$VENV_DIR"

log "Overlay Python environment ready"
log "  Activate with: source $VENV_DIR/bin/activate"
log "  Start overlay: python -m overlay.server"
log "  API docs at: http://localhost:7777/docs"
