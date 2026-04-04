# Netflix for Kodi — CastagnaIT Add-on

## Installation

The Netflix Kodi add-on is maintained by CastagnaIT:
- Repository: https://github.com/CastagnaIT/plugin.video.netflix

### Steps

1. **Install the CastagnaIT repository** in Kodi:
   - Settings → Add-ons → Install from zip file
   - Point to: `https://github.com/CastagnaIT/repository.castagnait/releases/download/v2.0.0/repository.castagnait-2.0.0.zip`
   - (Check the GitHub repo for the latest release URL)

2. **Install from the repository**:
   - Settings → Add-ons → Install from repository → CastagnaIT repository → Video Add-ons → Netflix

3. **First-run setup**:
   - Open the Netflix add-on
   - Select authentication method: **Email + Password** or **2FA**
   - Enter your Netflix credentials
   - The add-on will configure the MSL (Media Streaming Library) automatically

### Requirements
- A valid Netflix subscription
- Kodi 20 (Nexus) or newer
- The `inputstream.adaptive` add-on (usually bundled with Kodi)
- `inputstream.adaptive` with Widevine CDM for DRM content

### Widevine CDM on Pi 4
The install script (`setup/03_kodi_addons.sh`) installs the Widevine CDM arm64 library
automatically using the `ia-helper` tool from the CastagnaIT repository.

### 1080p on Pi 4
The Pi 4 can stream Netflix at up to **1080p** via the add-on.
4K requires a Pi 5 and a Netflix Premium plan.

### Known Limitations
- Netflix's terms of service technically prohibit third-party clients.
  Use at your own discretion.
- Multi-profile switching requires re-authentication.
