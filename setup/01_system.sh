#!/usr/bin/env bash
# setup/01_system.sh — System packages, X11 display stack, compositor
set -euo pipefail

log() { echo -e "\n\033[1;32m==>\033[0m $*"; }

log "Updating apt"
sudo apt-get update -y
sudo apt-get upgrade -y

log "Installing X11, window manager, compositor"
sudo apt-get install -y \
    xserver-xorg \
    xserver-xorg-video-fbdev \
    x11-xserver-utils \
    x11-utils \
    openbox \
    picom \
    xterm \
    unclutter \
    xdotool

log "Switching from Wayland to X11"
# raspi-config nonint do_wayland W1 forces X11 (legacy KMS + X)
sudo raspi-config nonint do_wayland W1 || \
    warn "raspi-config Wayland switch failed — check /boot/firmware/config.txt manually"

log "Configuring auto-login to X11 session for user pi"
# Set up lightdm-style auto-login (or configure for the actual user)
ACTUAL_USER="${SUDO_USER:-pi}"

# Create .xinitrc for the user
USER_HOME=$(getent passwd "$ACTUAL_USER" | cut -d: -f6)

cat > "$USER_HOME/.xinitrc" << 'XINITRC'
#!/bin/sh
# ~/.xinitrc — Started by startx / display manager

# Disable screen blanking and DPMS
xset s off
xset -dpms
xset s noblank

# Hide mouse cursor after 1 second of inactivity
unclutter -idle 1 -root &

# Start picom compositor (enables transparency for overlay)
picom --config /etc/picom.conf --daemon

# Start openbox WM
exec openbox-session
XINITRC
chown "$ACTUAL_USER:$ACTUAL_USER" "$USER_HOME/.xinitrc"
chmod +x "$USER_HOME/.xinitrc"

log "Writing picom compositor configuration"
sudo tee /etc/picom.conf > /dev/null << 'PICOMCONF'
# /etc/picom.conf — Lightweight compositor config for overlay transparency

# Backend: xrender works reliably on Pi 4
backend = "xrender";

# VSync — prevents tearing between Kodi and overlay
vsync = true;

# Shadows — disable for performance
shadow = false;

# Fading — disable for snappy transitions
fading = false;

# Transparency — the openclaw-overlay window is handled by pygame's SRCALPHA
# picom just needs to honour the window's alpha channel
opacity-rule = [];

# Mark fullscreen windows opaque (Kodi runs fullscreen)
mark-wmwin-focused = true;
mark-ovredir-focused = true;

# Log level
log-level = "warn";
PICOMCONF

log "Configuring openbox autostart (Kodi + overlay launch)"
OPENBOX_AUTOSTART_DIR="$USER_HOME/.config/openbox"
mkdir -p "$OPENBOX_AUTOSTART_DIR"

cat > "$OPENBOX_AUTOSTART_DIR/autostart" << 'AUTOSTART'
#!/bin/sh
# ~/.config/openbox/autostart — runs when openbox starts

# Wait for X11 to be ready
sleep 2

# Start Kodi in standalone mode (fullscreen, no WM chrome)
kodi --standalone &

# Wait for Kodi to get established before overlay starts
sleep 5

# Start the OpenClaw overlay service
cd /home/pi/ALLMHA
source /home/pi/ALLMHA/venv/bin/activate
python -m overlay.server &
AUTOSTART
chown "$ACTUAL_USER:$ACTUAL_USER" "$OPENBOX_AUTOSTART_DIR/autostart"
chmod +x "$OPENBOX_AUTOSTART_DIR/autostart"

log "Configuring X11 auto-start on boot (using getty + startx)"
# Create a systemd override so the pi user auto-logs in on tty1
sudo mkdir -p /etc/systemd/system/getty@tty1.service.d
sudo tee /etc/systemd/system/getty@tty1.service.d/autologin.conf > /dev/null << AUTOLOGIN
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin ${ACTUAL_USER} --noclear %I \$TERM
AUTOLOGIN

# Add startx to bash_profile if not already there
BASH_PROFILE="$USER_HOME/.bash_profile"
if ! grep -q "startx" "$BASH_PROFILE" 2>/dev/null; then
    cat >> "$BASH_PROFILE" << 'BASHPROFILE'

# Auto-start X11 on tty1
if [[ -z "$DISPLAY" ]] && [[ "$(tty)" == "/dev/tty1" ]]; then
    exec startx -- -nocursor 2>/tmp/x11.log
fi
BASHPROFILE
    chown "$ACTUAL_USER:$ACTUAL_USER" "$BASH_PROFILE"
fi

log "Installing Python build dependencies"
sudo apt-get install -y \
    python3 \
    python3-venv \
    python3-dev \
    python3-pip \
    build-essential \
    libssl-dev \
    libffi-dev

log "Installing SDL2 (pygame native dependency)"
sudo apt-get install -y \
    libsdl2-dev \
    libsdl2-image-dev \
    libsdl2-mixer-dev \
    libsdl2-ttf-dev

log "Installing font packages (for overlay text rendering)"
sudo apt-get install -y \
    fonts-dejavu \
    fonts-dejavu-core \
    fonts-dejavu-extra \
    xprop  # used to set X11 window class

log "Installing FFmpeg (for camera stream decoding)"
sudo apt-get install -y ffmpeg

log "System setup complete"
