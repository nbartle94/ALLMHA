# Australian Streaming Add-ons for Kodi

These add-ons provide access to free Australian streaming services.
All are installable via the official Kodi Add-on repository or GitHub.

---

## ABC iView
- **Add-on ID**: `plugin.video.abc_iview`
- **Install**: Kodi official repo → Video Add-ons → ABC iView
- **Content**: ABC1, ABC2, ABC Kids, ABC News, ABC Comedy — live and on-demand
- **No account required**

## SBS On Demand
- **Add-on ID**: `plugin.video.sbs`
- **Install**: Kodi official repo → Video Add-ons → SBS On Demand
- **GitHub**: https://github.com/xbmc/xbmc/
- **Content**: SBS, NITV, SBS World Movies — live and on-demand
- **No account required** (some content requires free SBS account)

## 9Now
- **Add-on ID**: `plugin.video.9now`
- **Install**: Search in Kodi repo or install from GitHub
- **GitHub**: https://github.com/matthuisman/slyguy.com.au (SlyGuy addons)
- **Content**: Channel 9, 9Gem, 9Life, 9Rush — on-demand
- **Free account required**

## 7Plus (7+)
- **Add-on ID**: `plugin.video.7plus`
- **Install**: SlyGuy repository (see below)
- **GitHub**: https://github.com/matthuisman/slyguy.com.au
- **Content**: Channel 7, 7Two, 7mate, 7flix — on-demand
- **Free account required**

## 10 Play
- **Add-on ID**: `plugin.video.ten_play`
- **Install**: SlyGuy repository or Kodi official repo
- **Content**: Channel 10, 10 Bold, 10 Peach — on-demand
- **Free account required**

---

## SlyGuy Repository (Recommended — all AU add-ons in one place)

SlyGuy (Matt Huisman) maintains a comprehensive Kodi repository of Australian
streaming add-ons including 9Now, 7+, Stan, Binge, and more.

**Repository URL**:
```
https://k.slyguy.xyz
```

**Install in Kodi**:
1. Settings → File Manager → Add Source
2. URL: `https://k.slyguy.xyz`  Name: `SlyGuy`
3. Settings → Add-ons → Install from zip file → SlyGuy → `repository.slyguy.zip`
4. Settings → Add-ons → Install from repository → SlyGuy Add-on Repository
5. Browse and install any AU add-on from the list

---

## Stan (SVOD — paid subscription)
- **Add-on ID**: `plugin.video.stan`
- **Install**: SlyGuy repository
- **Content**: Stan originals, movies, TV shows
- **Requires Stan subscription**

## Binge (SVOD — paid subscription)
- **Add-on ID**: `plugin.video.binge`
- **Install**: SlyGuy repository
- **Content**: HBO, Fox Showcase, etc.
- **Requires Binge subscription**

---

## Note on inputstream.adaptive
Most streaming add-ons require `inputstream.adaptive` for DASH/HLS streams.
This is included with Kodi by default on Pi OS. If missing:
```bash
sudo apt install kodi-inputstream-adaptive
```
