# ALOMAR Aurora Detection Bot 🌌

An automated bot that monitors public webcams for aurora borealis (northern lights) and posts detections to Bluesky. This repository is preconfigured for **ALOMAR** (Arctic Lidar Observatory for Middle Atmosphere Research) on Andøya, Norway — **69.2800° N, 16.0100° E** (69° 16.80' N, 016° 00.60' E).

**ALOMAR (BACC 6 all-sky camera) is the primary source** (ZWO ASI174MC, 185° fisheye, updated every 5 minutes); **Trolltinden is the only backup** (YR.no cam on Andøya).

<p align="center">
  <a href="https://kho.unis.no/data/BACC_ALOMAR.html">
    <img src="assets/alomar.jpg" alt="ALOMAR all-sky camera view over Andøya, Norway" width="500">
  </a>
</p>

*ALOMAR all-sky camera (BACC 6), Andøya. [Source page](https://kho.unis.no/data/BACC_ALOMAR.html) · [Image](https://kho.unis.no/upload/Alomar.jpg)*

## Why ALOMAR?

- **Location:** ALOMAR sits at 69.2800° N, 16.0100° E on Andøya, inside the auroral oval. At this geomagnetic latitude (around 67° N), Kp 1 is usually enough to see aurora, but this bot uses a conservative `min_kp_index: 3`.
- **Polar night:** The sun does not rise from late November to mid-January. The bot uses astronomical twilight from `sun_schedule.json`, so it still runs through the dark hours.
- **All-sky camera:** The BACC 6 camera (ZWO ASI174MC, F/1.4, 185° circular FOV) looks straight up, so it catches aurora overhead. Trolltinden is the only backup, adding a scenic view of west Andøya.
- **Weather context:** The [ALOMAR RMR Weather Station](https://alomar.andoyaspace.no/rmrlidar/html/weather-weewx/seasons/index.html) provides local temperature, wind, humidity and pressure — useful context, though not a cloud-cover feed.

## 🚀 Quick Start

### 1. Create your repository

Click **Use this template** (or clone this repository) to create your own. The template is ready to run for ALOMAR; for another location, update the configuration files below.

### 2. Configure your location

Edit the `location` values in `config.json`:

```json
{
  "location": {
    "name": "ALOMAR",
    "latitude": 69.28,
    "longitude": 16.01,
    "yr_location_id": "1-299319"
  }
}
```

Keep the other settings unless you want to tune the bot. The YR.no location ID `1-299319` is Andenes, Nordland — the nearest YR.no location to ALOMAR. To find an ID for another place, open its YR.no page and copy the numeric ID from the location/API URL.

### 3. Configure webcams

Edit `webcam_locations.json` to add or replace public image URLs. The repository is configured with exactly two cameras: **ALOMAR (BACC 6) as primary** and **Trolltinden as the only backup**.

```json
{
  "webcams": [
    {
      "place": "ALOMAR all-sky camera (BACC 6)",
      "urls": ["https://kho.unis.no/upload/Alomar.jpg"]
    },
    {
      "place": "Trolltinden, Andøya (west)",
      "urls": ["https://www.yr.no/webcams/2/600/trolltinden.jpg"]
    }
  ]
}
```

Use direct, publicly accessible image files (JPEG or PNG), not pages that embed the image. The BACC 6 feed updates every 5 minutes; the Trolltinden cam refreshes periodically. If ALOMAR is unavailable or in daylight, the bot falls back to Trolltinden, the only backup. `webcam_locations.example.json` contains the full list.

### 4. Set up GitHub Actions

In your repository, go to **Settings → Secrets and variables → Actions** and add:

- `BSKY_HANDLE`: your Bluesky handle
- `BSKY_PASSWORD`: a Bluesky app password (Settings → App Passwords)
- `COPILOT_PAT`: a fine-grained GitHub PAT for the Copilot CLI (requirements below)

The workflows use the repository's built-in `GITHUB_TOKEN` for automated commits; `COPILOT_PAT` is not used for Git pushes and needs its own permissions.

Go to the **Actions** tab and enable the workflows. The bot runs during local astronomical darkness and when YR.no's Kp forecast passes the configured threshold.

### 5. Test your setup

Manually trigger **Aurora Borealis Bot** from the Actions tab with **Run workflow**. Normal manual runs still require the darkness and Kp checks.

#### Debug mode (manual runs)

In the **Run workflow** form, enable **debug_mode**. For manual runs this bypasses the darkness/Kp gates, runs the Copilot preflight and per-image checks, logs whether Copilot confirms or denies aurora, and does not post to Bluesky. Use it to validate `COPILOT_PAT` safely. Scheduled runs are unaffected and still post when the checks pass.

## 📋 Configuration Reference

### Kp Index Settings

The Kp gate is inclusive: a run starts when the YR.no Kp index is greater than or equal to `min_kp_index`.

- `min_kp_index: 1` — very sensitive; best for 66–74° N if you want maximum sensitivity.
- `min_kp_index: 2` — moderate; good for roughly 62–66° N.
- `min_kp_index: 3` — **ALOMAR setting**; conservative, fewer posts and false positives.
- `min_kp_index: 4+` — only strong events / lower latitudes.

This repository is configured with `min_kp_index: 3`. At ALOMAR's latitude Kp 1 is often enough to see aurora, but 3 reduces posts and false positives; lower it to 1–2 if you want more detections.

See the [YR.no aurora forecast documentation](https://hjelp.yr.no/hc/en-us/articles/4411702484754-Aurora-forecast-on-Yr) for the latitude threshold table.

### Location-Specific Tips

**ALOMAR / Andøya (69.28° N, 16.01° E)**
- YR.no coverage is excellent; use the Andenes ID `1-299319`.
- The current setting is `min_kp_index: 3` (conservative). Kp 1 is often enough at this latitude, but 3 reduces posts; lower it to 1–2 if you want more detections.
- Prefer the all-sky camera for overhead aurora; Trolltinden is the only backup and adds a horizon/context view.
- Polar night: the sun stays below the horizon, but the bot still runs during astronomical darkness. Check the twilight times in `sun_schedule.json`.

**Norway / Northern Scandinavia (other sites)**
- YR.no coverage is excellent; choose the nearest location ID.
- For 66–74° N, start at 1–2 (ALOMAR uses 3, conservatively); for roughly 62–66° N, use 2; for roughly 60–62° N, use 3.

**Scotland / Northern UK**
- Check YR.no availability first.
- Increase `min_kp_index` to 3–4 (less frequent events).
- Best months: Sep–Mar.

**Canada / Alaska**
- YR.no may not cover your area.
- Verify the location ID before setup.
- Consider a local aurora/Kp source if YR.no is unavailable.

## 🔧 How It Works

### Detection Pipeline

1. **Darkness gate** — reads the cached astronomical twilight times in `sun_schedule.json` and exits if it is not dark. At ALOMAR in mid-December, astronomical night is roughly 16:10–05:39 UTC.
2. **Kp index gate** — queries the YR.no aurora forecast for location `1-299319` and exits if Kp is below `min_kp_index`.
3. **Image download** — fetches frames from the configured cameras, starting with the BACC 6 ALOMAR all-sky camera (primary), then Trolltinden (the only backup).
4. **Burnt-in timestamp OCR** — OCRs each frame (RapidOCR) and parses the camera timestamp. ALOMAR burns in `DD.MM.YY HH:MM:SS UTC`; Trolltinden burns in `YYYY-MM-DD kl HH:MM` local. Missing/unreadable timestamps or timestamps older than `image_max_age_minutes` (default 15) are skipped.
5. **Color pre-filter** — fast heuristic for aurora colors (green/purple) in the frame.
6. **AI confirmation** — GitHub Copilot (auto model selection) validates aurora presence.
7. **Posting** — uploads to Bluesky with location metadata.

### Resource Management

- Bash checks for speed (~10x faster than Python for the Kp/darkness gates).
- Early exits save processing time when conditions are unfavorable.
- The color pre-filter reduces AI API calls.
- The schedule updates automatically from the sunrise-sunset API, including polar-night twilight times.
- Cameras are shuffled and processed in slices, with progress saved in `shuffle_state.json`.

### Image Freshness (OCR)

Each downloaded frame is OCR'd for the timestamp burned into the image. ALOMAR uses `DD.MM.YY HH:MM:SS UTC`; Trolltinden uses `YYYY-MM-DD kl HH:MM` local time. If the timestamp cannot be read/parsed, or is older than `image_max_age_minutes` (default 15), the frame is skipped rather than analyzed/posted. Override with `MAX_IMAGE_AGE_MINUTES`.

## 🛠️ Advanced Configuration

### Environment Variables Override

Override `config.json` values with environment variables:

```bash
MIN_KP=1
MAX_RUNTIME_MINUTES=30
IMAGES_PER_SESSION=50
MAX_IMAGE_AGE_MINUTES=10
CONFIG_FILE=config.custom.json
```

### AI Model

The workflow installs GitHub Copilot CLI and uses its `auto` model selection to choose an eligible vision-capable model. The workflow passes `COPILOT_PAT` to the CLI as `GH_TOKEN`; the bot itself does not use it for GitHub API or Git operations.

The AI prompt includes a known negative example (`assets/negative_alomar.jpg`, a green-lit landscape/no-aurora frame) as a second image. The model is asked to judge image 1 only and to reject city lights, headlights, windows, vegetation, clouds, twilight, stars/moon, lens flare, and camera green tint.

#### COPILOT_PAT requirements

- Use a **fine-grained PAT** (`github_pat_`), owned by a **personal account** (not an organization). The Copilot Requests permission is only available on user-owned fine-grained PATs. Classic PATs (`ghp_`) are not supported by the Copilot CLI.
- Add the **Copilot Requests** account permission: [fine-grained token settings](https://github.com/settings/personal-access-tokens/new) → Permissions → **Account** → Add permissions → Copilot Requests. Metadata read-only is automatic/mandatory.
- Choose the minimum repository access. This repo is public, so **Public repositories** is enough for the image-only prompt; if you need the CLI to access the repo, use **Only select repositories** → `turbolego/bleik-nordlys-bluesky` and grant the minimum read permissions. No Contents or repository write permissions are needed for this workflow.
- The token owner must have Copilot access (all Copilot plans; if org-provided, the org's Copilot CLI policy must be enabled).
- Set an expiration and store the token as the `COPILOT_PAT` Actions secret.

The workflow's `permissions: contents: write` applies to the built-in `GITHUB_TOKEN`, not to `COPILOT_PAT`; the PAT's permissions are configured when you create it.

If the secret is missing, classic, or lacks Copilot Requests, the AI confirmation fails and the bot skips the post for aurora-like images (it logs `Could not verify with AI`), so the token is effectively required for posting.

## 📊 Monitoring

### Kp Index Logs

Location: `kp_data/YYYY/MM/YYYY_MM.jsonl`

Example entry:

```json
{
  "timestamp": "2026-12-23T20:45:00Z",
  "location_id": "1-299319",
  "yr": {
    "kp_index": 2,
    "aurora_value": 0.22,
    "triggered": true
  }
}
```

### Workflow Runs

- Check the Actions tab for execution history.
- Failures upload diagnostic logs automatically.
- The `update-sun-schedule` workflow refreshes `sun_schedule.json` and the cron schedule daily at 02:00 UTC.

## 🐛 Troubleshooting

**"Not dark enough"** — Expected during daylight or twilight; the bot exits to save resources. At ALOMAR, the summer night is short or absent (the sun may not reach astronomical darkness), so runs may be rare then.

**"Polar night / sun never rises"** — Expected from late November to mid-January. The bot still uses astronomical twilight, not sunrise/sunset, so it can run through the dark hours. Check `sun_schedule.json` for the current twilight window.

**"Kp below threshold"** — Aurora activity is too low. ALOMAR currently uses `min_kp_index: 3` (conservative); lower it to 1–2 for more detections, or raise it to 4+ for fewer. If the YR.no feed is stale, check the [YR.no aurora page](https://www.yr.no/) for Andenes.

**"YR.no location not found"** — Invalid `yr_location_id`. ALOMAR uses `1-299319` (Andenes); verify the ID in the YR.no location/API URL.

**"No webcams configured"** — Check that `webcam_locations.json` exists and has direct image URLs.

**"Image download failed"** — A camera may be offline, in daylight, or under maintenance. The bot falls back to Trolltinden, the only backup. Check the [BACC 6 ALOMAR page](https://kho.unis.no/data/BACC_ALOMAR.html) or the [Trolltinden cam](https://www.yr.no/webcams/2/600/trolltinden.jpg).

**"AI rate limit"** — Temporary; the bot skips AI checks until the quota resets.

## 🔒 Privacy & Ethics

- Only processes public webcam feeds.
- No personal data is collected or stored.
- Images are deleted immediately after processing.
- Respects API rate limits and terms of service.
- Posts are clearly attributed to the bot account.

## 📚 References

- [BACC 6 Andøya Space (ALOMAR)](https://kho.unis.no/data/BACC_ALOMAR.html) — all-sky camera feed used as the primary source (ZWO ASI174MC, F/1.4 fisheye, 185° circular FOV, updated every 5 minutes).
- [BACC #5 – Color All Sky Camera in Skibotn](https://fox.phys.uit.no/ASC/BACC.html) — BACC network reference page (UiT/UiO/UNIS/FMI).
- [ALOMAR RMR Weather Station](https://alomar.andoyaspace.no/rmrlidar/html/weather-weewx/seasons/index.html) — local temperature, wind, humidity and pressure.
- [YR.no aurora forecast](https://www.yr.no/) — Kp/aurora forecast; Andenes location ID `1-299319`.
- [sunrise-sunset.org](https://sunrise-sunset.org/) — astronomical twilight times used by the darkness gate.
- [YR.no aurora forecast documentation](https://hjelp.yr.no/hc/en-us/articles/4411702484754-Aurora-forecast-on-Yr) — latitude/Kp threshold table.

Hero image: BACC 6 ALOMAR camera frame from [kho.unis.no](https://kho.unis.no/upload/Alomar.jpg), retrieved 2026-12-23.

## 📜 License

MIT License — feel free to use this template and configure it for your location!

## 🙏 Credits

- Aurora forecast data: [YR.no](https://www.yr.no/)
- Sun times: [sunrise-sunset.org](https://sunrise-sunset.org/)
- All-sky cameras: BACC 6 ALOMAR ([kho.unis.no](https://kho.unis.no/data/BACC_ALOMAR.html)), part of the BACC network (UiT, UiO, UNIS, FMI).
- Local weather: [ALOMAR RMR Weather Station](https://alomar.andoyaspace.no/rmrlidar/html/weather-weewx/seasons/index.html)
- AI vision: GitHub Copilot CLI with automatic model selection
- Social platform: [Bluesky](https://bsky.app/)

---

**Lykke til med nordlys-jakten!** 🌌✨