# Aurora Borealis Detection Bot 🌌

An automated bot that monitors public webcams for aurora borealis (northern lights) and posts detections to Bluesky. Use this repository as a template and configure it for any location with public webcam images and YR.no coverage. It is preconfigured for Lommedalen.

Example:

<a href="https://bsky.app/profile/lommedalennordlys.bsky.social/post/3m6i63w5dts2b">
<img
    src="https://github.com/user-attachments/assets/a6e888c8-a53d-4b37-9c0d-134617d04fca"
    alt="Bluesky post showing an aurora alert from Lommedalen Nordlys"
    width="500">
</a>

## 🚀 Quick Start for Your Location

### 1. Create Your Repository

Click **Use this template** to create your own repository. The template is ready to run for Lommedalen; for another location, update the two configuration files below.

### 2. Configure Your Location

Edit the `location` values in `config.json`:

```json
{
  "location": {
    "name": "Lommedalen",
    "latitude": 59.95,
    "longitude": 10.466667,
    "yr_location_id": "1-72662"
  }
}
```

Keep the other settings in the file unless you want to tune the bot. To find the YR.no location ID, open the location's page and copy the ID after `/andre-varsler/` in its URL. Lommedalen's ID is `1-72662`.

### 3. Configure Webcams

Edit `webcam_locations.json` to add or replace public webcam image URLs. For example, the Lommedalen YR page lists these nearby Tryvann and Sylling cameras:

```json
{
    "webcams": [
        {
            "place": "Tryvann - north-west",
            "urls": ["https://www.yr.no/webcams/1/600/tryvann/1.jpg"]
        },
        {
            "place": "Sylling - north",
            "urls": ["https://www.yr.no/webcams/1/600/sylling/1.jpg"]
        }
    ]
}
```

Use direct, publicly accessible image URLs (JPEG recommended), not pages that embed the image. `webcam_locations.example.json` includes the Tryvann and Sylling cameras as examples.

### 4. Set Up GitHub Actions

In your repository, go to **Settings → Secrets and variables → Actions** and add:

- `BSKY_HANDLE`: Your Bluesky handle
- `BSKY_PASSWORD`: A Bluesky app password (Settings → App Passwords)
- `COPILOT_PAT`: A GitHub token with GitHub Copilot access for Copilot CLI

The workflows use the repository's built-in `GITHUB_TOKEN` for automated commits; no separate GitHub push token is needed.

Go to the **Actions** tab and enable the workflows. The bot runs during local astronomical darkness and when YR.no's Kp forecast passes the configured threshold.

### 5. Test Your Setup

Manually trigger **Aurora Borealis Bot** from the Actions tab with **Run workflow**. The darkness and Kp checks still apply to manual runs.

## 📋 Configuration Reference

### Kp Index Settings

- `min_kp_index: 2` - Very sensitive, many false positives, best for high latitudes (>65°N)

- `min_kp_index: 3` - **Recommended default**, good balance

- `min_kp_index: 4` - Conservative, fewer detections but higher quality

- `min_kp_index: 5+` - Only major aurora events

### Location-Specific Tips

**Norway/Northern Scandinavia**

- YR.no coverage is excellent

- Use `min_kp_index: 3` (default)

- Winter months (Oct-Mar) have best conditions

**Scotland/Northern UK**

- Check YR.no availability first

- Increase `min_kp_index: 4` (less frequent events)

- Best months: Sep-Mar

**Canada/Alaska**

- YR.no may not cover your area

- Verify location ID availability before setup

## 🔧 How It Works

### Detection Pipeline

1. **Darkness Gate** – Checks astronomical twilight; exits if not dark

1. **Kp Index Gate** – Queries YR.no aurora forecast; exits if below threshold

1. **Image Download** – Fetches frames from the configured webcam URLs

1. **Color Pre-filter** – Fast heuristic for aurora colors (green/purple)

1. **AI Confirmation** – GitHub Copilot (Auto model selection) validates aurora presence

1. **Posting** – Uploads to Bluesky with location metadata

### Resource Management

- Bash scripts for speed (~10x faster than Python for checks)

- Early exits save processing time when conditions unfavorable

- Color pre-filter reduces AI API calls by 70-80%

- Automatic schedule adjustment based on sunset/sunrise times

## 🛠️ Advanced Configuration

### Environment Variables Override

You can override config.json values with environment variables:

```bash
MIN_KP=4
MAX_RUNTIME_MINUTES=30
IMAGES_PER_SESSION=50
CONFIG_FILE=config.custom.json
```

### AI Model

The workflow installs GitHub Copilot CLI and uses its `auto` model selection to choose an
eligible vision-capable model. Add a `COPILOT_PAT` Actions secret with GitHub Copilot access;
the workflow passes it to the CLI as `GH_TOKEN`.

## 📊 Monitoring

### KP Index Logs

Location: `kp_data/YYYY/MM/YYYY_MM.jsonl`

```json
{
  "timestamp": "2025-11-29T05:18:57Z",
  "location_id": "1-72662",
  "yr": {
    "kp_index": 3,
    "aurora_value": 0,
    "triggered": false
  }
}
```

### Workflow Runs

- Check Actions tab for execution history

- Failures upload diagnostic logs automatically

## 🐛 Troubleshooting

**"Not dark enough"**✓ Expected during daylight - bot exits quickly to save resources

**"Kp below threshold"**✓ Aurora activity too low - adjust `min_kp_index` lower if needed

**"YR.no location not found"**✗ Invalid `yr_location_id` - verify the ID in the YR.no location URL

**"No webcams configured"**✗ Check `webcam_locations.json` exists and has valid URLs

**"AI rate limit"**✓ Temporary - bot will skip AI checks until quota resets

## 🔒 Privacy & Ethics

- Only processes public webcam feeds

- No personal data collected or stored

- Images deleted immediately after processing

- Respects API rate limits and terms of service

- Posts are clearly attributed to bot account

## 📜 License

MIT License - Feel free to use this template and configure it for your location!

## 🙏 Credits

- Aurora forecast data: [YR.no](https://www.yr.no/)

- Sun times: [sunrise-sunset.org](https://sunrise-sunset.org/)

- AI vision: GitHub Copilot CLI with automatic model selection

- Social platform: [Bluesky](https://bsky.app/)

---

**Lykke til med nordlys-jakten!** 🌌✨