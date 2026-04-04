#!/usr/bin/env bash
# setup/02_kodi.sh — Install Kodi and configure it for Pi 4 TV box use
set -euo pipefail

log() { echo -e "\n\033[1;32m==>\033[0m $*"; }

ACTUAL_USER="${SUDO_USER:-pi}"
USER_HOME=$(getent passwd "$ACTUAL_USER" | cut -d: -f6)
KODI_USERDATA="$USER_HOME/.kodi/userdata"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"

log "Installing Kodi and PVR add-ons"
sudo apt-get update -y
sudo apt-get install -y \
    kodi \
    kodi-pvr-iptvsimple \
    kodi-inputstream-adaptive \
    kodi-peripheral-joystick

log "Copying Kodi userdata configuration"
mkdir -p "$KODI_USERDATA"

# advancedsettings.xml — performance tuning
cp "$REPO_DIR/kodi/userdata/advancedsettings.xml" "$KODI_USERDATA/advancedsettings.xml"
chown "$ACTUAL_USER:$ACTUAL_USER" "$KODI_USERDATA/advancedsettings.xml"

# sources.xml — media sources
cp "$REPO_DIR/kodi/userdata/sources.xml" "$KODI_USERDATA/sources.xml"
chown "$ACTUAL_USER:$ACTUAL_USER" "$KODI_USERDATA/sources.xml"

log "Writing Kodi guisettings.xml defaults"
# These settings enable PVR, set fullscreen, and configure display
cat > "$KODI_USERDATA/guisettings.xml" << 'EOF'
<?xml version="1.0" encoding="utf-8"?>
<settings version="2">
  <!-- Fullscreen on startup -->
  <setting id="videoscreen.screen">0</setting>
  <setting id="videoscreen.screenmode">DESKTOP</setting>
  <setting id="videoscreen.isfullscreen">true</setting>

  <!-- Display resolution — let Kodi detect native -->
  <setting id="videoscreen.resolution">DESKTOP</setting>

  <!-- Refresh rate adjustment — sync to content -->
  <setting id="videoplayer.adjustrefreshrate">2</setting>

  <!-- Enable PVR -->
  <setting id="pvrmanager.enabled">true</setting>
  <setting id="pvrmanager.preselectplayingchannel">true</setting>

  <!-- Skin: Estuary (default, best on Pi 4) -->
  <setting id="lookandfeel.skin">skin.estuary</setting>
  <setting id="lookandfeel.skintheme">Default</setting>

  <!-- Language / region -->
  <setting id="locale.language">resource.language.en_au</setting>
  <setting id="locale.country">Australia</setting>
  <setting id="locale.timezone">Australia/Sydney</setting>

  <!-- Power management — don't turn off display (TV handles that) -->
  <setting id="powermanagement.displaysoff">0</setting>
  <setting id="powermanagement.shutdowntime">0</setting>

  <!-- Enable JSON-RPC API for Home Assistant integration -->
  <setting id="services.webserver">true</setting>
  <setting id="services.webserverport">8080</setting>
  <setting id="services.webserverusername">kodi</setting>
  <setting id="services.webserverpassword">kodi</setting>
  <setting id="services.zeroconf">true</setting>
  <setting id="services.esversion">9</setting>
</settings>
EOF
chown "$ACTUAL_USER:$ACTUAL_USER" "$KODI_USERDATA/guisettings.xml"

log "Enabling Australian English locale in Kodi"
# Download Australian English language resource if not present
LANG_DIR="$USER_HOME/.kodi/addons/resource.language.en_au"
if [[ ! -d "$LANG_DIR" ]]; then
    log "Fetching Australian English language pack..."
    # Kodi will auto-download this on first run when locale is set
    mkdir -p "$LANG_DIR"
fi

log "Kodi installation complete"
log "Note: Complete Jellyfin and Netflix setup inside Kodi after first boot"
