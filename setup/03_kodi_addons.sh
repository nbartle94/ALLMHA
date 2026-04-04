#!/usr/bin/env bash
# setup/03_kodi_addons.sh — Download and configure Kodi add-ons
#   - Jellyfin for Kodi (official)
#   - SlyGuy repository (9Now, 7Plus, SBS, 10Play, Stan, etc.)
#   - Netflix (CastagnaIT) — credentials entered manually in Kodi
#   - inputstream.adaptive Widevine CDM (for DRM content)
set -euo pipefail

log() { echo -e "\n\033[1;32m==>\033[0m $*"; }
warn() { echo -e "\033[1;33mWARN:\033[0m $*"; }

ACTUAL_USER="${SUDO_USER:-pi}"
USER_HOME=$(getent passwd "$ACTUAL_USER" | cut -d: -f6)
KODI_ADDONS_DIR="$USER_HOME/.kodi/addons"
KODI_ADDON_DATA="$USER_HOME/.kodi/userdata/addon_data"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
TMP_DIR=$(mktemp -d)

mkdir -p "$KODI_ADDONS_DIR" "$KODI_ADDON_DATA"

# ---------------------------------------------------------------------------
# 1. Jellyfin for Kodi
# ---------------------------------------------------------------------------
log "Installing Jellyfin for Kodi add-on"
JELLYFIN_REPO_URL="https://repo.jellyfin.org/releases/client/kodi/repository.jellyfin.kodi.zip"
JELLYFIN_REPO_ZIP="$TMP_DIR/repository.jellyfin.kodi.zip"

curl -fsSL "$JELLYFIN_REPO_URL" -o "$JELLYFIN_REPO_ZIP" || \
    warn "Could not download Jellyfin repo — install manually from https://jellyfin.org/docs/general/clients/kodi"

if [[ -f "$JELLYFIN_REPO_ZIP" ]]; then
    unzip -qo "$JELLYFIN_REPO_ZIP" -d "$KODI_ADDONS_DIR"
    log "Jellyfin repo installed. Kodi will auto-download plugin.video.jellyfin on first run."
fi

# Copy our config template
JELLYFIN_DATA_DIR="$KODI_ADDON_DATA/plugin.video.jellyfin"
mkdir -p "$JELLYFIN_DATA_DIR"
cp "$REPO_DIR/kodi/addons/addon_configs/plugin.video.jellyfin/settings.xml" \
   "$JELLYFIN_DATA_DIR/settings.xml"
chown -R "$ACTUAL_USER:$ACTUAL_USER" "$JELLYFIN_DATA_DIR"

# ---------------------------------------------------------------------------
# 2. SlyGuy Repository (AU streaming: 9Now, 7Plus, SBS, 10Play, Stan, Binge)
# ---------------------------------------------------------------------------
log "Installing SlyGuy repository for Australian streaming add-ons"
SLYGUY_REPO_URL="https://k.slyguy.xyz/repository.slyguy.zip"
SLYGUY_REPO_ZIP="$TMP_DIR/repository.slyguy.zip"

curl -fsSL "$SLYGUY_REPO_URL" -o "$SLYGUY_REPO_ZIP" || \
    warn "Could not download SlyGuy repo — install manually: https://k.slyguy.xyz"

if [[ -f "$SLYGUY_REPO_ZIP" ]]; then
    unzip -qo "$SLYGUY_REPO_ZIP" -d "$KODI_ADDONS_DIR"
    log "SlyGuy repo installed. Browse from Kodi: Add-ons > Install from repository > SlyGuy"
fi

# ---------------------------------------------------------------------------
# 3. PVR IPTV Simple — slugguy AU IPTV config
# ---------------------------------------------------------------------------
log "Configuring PVR IPTV Simple for slugguy AU IPTV"
IPTV_DATA_DIR="$KODI_ADDON_DATA/pvr.iptvsimple"
mkdir -p "$IPTV_DATA_DIR"
cp "$REPO_DIR/kodi/addons/addon_configs/pvr.iptvsimple/settings.xml" \
   "$IPTV_DATA_DIR/settings.xml"
chown -R "$ACTUAL_USER:$ACTUAL_USER" "$IPTV_DATA_DIR"

# Enable the PVR add-on in Kodi's addon database
# Kodi will pick this up after next start
KODI_DB_DIR="$USER_HOME/.kodi/userdata/Database"
mkdir -p "$KODI_DB_DIR"

# ---------------------------------------------------------------------------
# 4. Netflix (CastagnaIT) — download repo, credentials entered via Kodi UI
# ---------------------------------------------------------------------------
log "Installing CastagnaIT repository (Netflix add-on)"
NETFLIX_REPO_URL="https://github.com/CastagnaIT/repository.castagnait/releases/download/v2.0.0/repository.castagnait-2.0.0.zip"
NETFLIX_REPO_ZIP="$TMP_DIR/repository.castagnait.zip"

curl -fsSL -L "$NETFLIX_REPO_URL" -o "$NETFLIX_REPO_ZIP" || \
    warn "Could not download CastagnaIT repo — install manually from GitHub"

if [[ -f "$NETFLIX_REPO_ZIP" ]]; then
    unzip -qo "$NETFLIX_REPO_ZIP" -d "$KODI_ADDONS_DIR"
    log "CastagnaIT repo installed."
    log "In Kodi: Add-ons > Install from repository > CastagnaIT > Video > Netflix"
fi

# ---------------------------------------------------------------------------
# 5. Widevine CDM for DRM content (Netflix, Stan, Binge)
# ---------------------------------------------------------------------------
log "Installing Widevine CDM for DRM streams"
# inputstream.adaptive can download this itself the first time it's needed.
# We pre-install it here to avoid the Kodi UI prompt.
WIDEVINE_DIR="/usr/lib/chromium-browser"
if command -v chromium-browser &>/dev/null; then
    log "Chromium found — Widevine CDM may already be present via Chromium"
else
    log "Installing chromium for Widevine CDM"
    sudo apt-get install -y chromium-browser || \
        warn "chromium-browser not available — Widevine will be downloaded by inputstream.adaptive on first DRM play"
fi

# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------
rm -rf "$TMP_DIR"
chown -R "$ACTUAL_USER:$ACTUAL_USER" "$KODI_ADDONS_DIR" "$KODI_ADDON_DATA"

log "Kodi add-ons installed"
log ""
log "After reboot, in Kodi:"
log "  1. Settings > Add-ons > Install from repository > Jellyfin > Video > Jellyfin"
log "     Then open Jellyfin add-on and enter your server URL"
log "  2. Settings > Add-ons > Install from repository > CastagnaIT > Video > Netflix"
log "     Then open Netflix and sign in"
log "  3. TV > Channels should show slugguy AU IPTV channels automatically"
log "  4. For 9Now, 7+, SBS etc: Add-ons > Install from repository > SlyGuy"
