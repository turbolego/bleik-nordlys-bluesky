#!/usr/bin/env python3
"""Combined YR.no aurora observations + NOAA Kp/OVATION KP check.

YR.no's per-location aurora forecast is primary because it is specific to the
camera/location. NOAA's planetary Kp product is the fallback/cross-check, and
NOAA's OVATION grid is a low-Kp / high-latitude trigger. The workflow calls
this script instead of the old YR-only bash check.

Exit codes:
    0 = aurora trigger active
    1 = no trigger (data was available)
    2 = all data sources failed
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_CONFIG = Path("config.json")
DEFAULT_YR_OBSERVATIONS_URL = (
    "https://www.yr.no/api/v0/locations/{location_id}/auroraobservations?language=nb"
)
DEFAULT_NOAA_KP_URL = (
    "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
)
DEFAULT_NOAA_OVATION_URL = (
    "https://services.swpc.noaa.gov/json/ovation_aurora_latest.json"
)
DEFAULT_OVATION_THRESHOLD = 20.0
DEFAULT_NORTH_WINDOW = 4.0
DEFAULT_LON_WINDOW = 2.0
MAX_NOAA_KP_AGE_MINUTES = 360
USER_AGENT = "AuroraBot/1.0"


def load_config(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_timezone(name: str) -> tzinfo:
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo(name)
    except Exception:
        # Norway is UTC+1 in winter; this fallback only matters if tzdata is absent.
        return timezone(timedelta(hours=1))


def parse_float(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_datetime(value: Any, default_tz: tzinfo) -> Optional[datetime]:
    if value is None:
        return None
    try:
        text = str(value).strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=default_tz)
        return dt
    except ValueError:
        return None


def fetch_json(url: str, timeout: int = 20) -> Any:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def get_location(config: Dict[str, Any]) -> Dict[str, Any]:
    location = config.get("location") or {}
    return {
        "name": location.get("name", "Unknown"),
        "latitude": float(location["latitude"]),
        "longitude": float(location["longitude"]),
        "yr_location_id": location.get("yr_location_id"),
        "time_zone": location.get("time_zone")
        or config.get("aurora", {}).get("time_zone")
        or "Europe/Oslo",
    }


def get_settings(config: Dict[str, Any]) -> Dict[str, Any]:
    aurora = config.get("aurora") or {}
    api = config.get("api") or {}
    return {
        "min_kp": float(aurora.get("min_kp_index", 3)),
        "ovation_threshold": float(
            aurora.get("ovation_threshold", DEFAULT_OVATION_THRESHOLD)
        ),
        "north_window": float(
            aurora.get("ovation_north_window", DEFAULT_NORTH_WINDOW)
        ),
        "lon_window": float(aurora.get("ovation_lon_window", DEFAULT_LON_WINDOW)),
        "yr_observations_url": api.get(
            "yr_aurora_observations_url", DEFAULT_YR_OBSERVATIONS_URL
        ),
        "noaa_kp_url": api.get("noaa_kp_url", DEFAULT_NOAA_KP_URL),
        "noaa_ovation_url": api.get(
            "noaa_ovation_url", DEFAULT_NOAA_OVATION_URL
        ),
    }


def fetch_yr_observations(
    location_id: str,
    tz: tzinfo,
    url_template: str,
    timeout: int = 20,
) -> Dict[str, Any]:
    url = url_template.format(location_id=location_id)
    data = fetch_json(url, timeout=timeout)
    forecast = data.get("auroraForecast")
    if not isinstance(forecast, dict):
        raise ValueError("YR response has no auroraForecast object")
    intervals = forecast.get("shortIntervals") or []
    if not intervals:
        raise ValueError("YR auroraForecast has no shortIntervals")

    now = datetime.now(tz)
    current = None
    for interval in intervals:
        start = parse_datetime(interval.get("start"), tz)
        end = parse_datetime(interval.get("end"), tz)
        if start and end and start <= now < end:
            current = interval
            break
    if current is None:
        # Fall back to the latest interval that has started; the API should
        # normally include the current hour.
        past = []
        for interval in intervals:
            start = parse_datetime(interval.get("start"), tz)
            if start and start <= now:
                past.append((start, interval))
        if past:
            current = max(past, key=lambda item: item[0])[1]
        else:
            current = intervals[0]

    condition = current.get("condition") or {}
    return {
        "updated": forecast.get("updated"),
        "start": forecast.get("start"),
        "end": forecast.get("end"),
        "interval": current,
        "interval_start": current.get("start"),
        "interval_end": current.get("end"),
        "kp": parse_float(current.get("kpIndex")),
        "aurora": parse_float(current.get("auroraValue")),
        "condition": condition.get("text"),
    }


def fetch_noaa_kp(
    url: str,
    timeout: int = 20,
    max_age_minutes: int = MAX_NOAA_KP_AGE_MINUTES,
) -> Dict[str, Any]:
    data = fetch_json(url, timeout=timeout)
    if not isinstance(data, list) or not data:
        raise ValueError("NOAA Kp response is not a non-empty list")
    entry = data[-1]
    kp = parse_float(entry.get("Kp", entry.get("kp_index")))
    if kp is None:
        raise ValueError("NOAA Kp entry has no numeric Kp/kp_index value")
    time_tag = entry.get("time_tag")
    age_minutes = None
    if time_tag:
        observed = parse_datetime(time_tag, timezone.utc)
        if observed:
            age_minutes = (datetime.now(timezone.utc) - observed).total_seconds() / 60.0
    stale = age_minutes is not None and age_minutes > max_age_minutes
    return {
        "kp": kp,
        "time_tag": time_tag,
        "age_minutes": age_minutes,
        "stale": stale,
    }


def as_float(value: Any) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def compute_ovation_peak(
    coordinates: List[Any],
    latitude: float,
    longitude: float,
    north_window: float = DEFAULT_NORTH_WINDOW,
    lon_window: float = DEFAULT_LON_WINDOW,
) -> float:
    """Peak OVATION value in [lat, lat+north_window] x [longitude +/- lon_window]."""
    peak = 0.0
    for point in coordinates:
        if isinstance(point, dict):
            point_lon = as_float(point.get("longitude", point.get("lon")))
            point_lat = as_float(point.get("latitude", point.get("lat")))
            value = as_float(
                point.get(
                    "aurora_value",
                    point.get("value", point.get("aurora")),
                )
            )
        elif isinstance(point, (list, tuple)) and len(point) >= 3:
            point_lon = as_float(point[0])
            point_lat = as_float(point[1])
            value = as_float(point[2])
        else:
            continue
        if point_lon is None or point_lat is None or value is None:
            continue
        # Wrap longitude so the window also works near 0/360 degrees.
        lon_delta = abs((point_lon - longitude + 180.0) % 360.0 - 180.0)
        if latitude <= point_lat <= latitude + north_window and lon_delta <= lon_window:
            if value > peak:
                peak = value
    return peak


def fetch_ovation(
    latitude: float,
    longitude: float,
    north_window: float,
    lon_window: float,
    url: str,
    timeout: int = 20,
) -> Dict[str, Any]:
    data = fetch_json(url, timeout=timeout)
    coordinates = data.get("coordinates")
    if not isinstance(coordinates, list):
        raise ValueError("OVATION response has no coordinates array")
    return {
        "peak": compute_ovation_peak(
            coordinates,
            latitude,
            longitude,
            north_window=north_window,
            lon_window=lon_window,
        ),
        "observation_time": data.get("Observation Time"),
        "forecast_time": data.get("Forecast Time"),
        "points": len(coordinates),
    }


def ovation_band(peak: float) -> str:
    if peak >= 50:
        return "high"
    if peak >= 25:
        return "good"
    if peak >= 10:
        return "faint"
    return "very low"


def decide(
    yr: Optional[Dict[str, Any]],
    noaa_kp: Optional[Dict[str, Any]],
    ovation: Optional[Dict[str, Any]],
    min_kp: float,
    ovation_threshold: float,
) -> Dict[str, Any]:
    """Apply the source precedence: YR Kp, NOAA Kp, then OVATION."""
    yr_kp = yr.get("kp") if yr else None
    noaa_value = noaa_kp.get("kp") if noaa_kp and not noaa_kp.get("stale") else None
    ovation_peak = ovation.get("peak") if ovation else None

    if yr_kp is not None and yr_kp >= min_kp:
        return {
            "triggered": True,
            "source": "yr",
            "kp_value": yr_kp,
            "reason": f"YR kpIndex {yr_kp:.1f} >= {min_kp:.1f}",
        }
    if noaa_value is not None and noaa_value >= min_kp:
        return {
            "triggered": True,
            "source": "noaa_kp",
            "kp_value": noaa_value,
            "reason": f"NOAA Kp {noaa_value:.1f} >= {min_kp:.1f}",
        }
    if ovation_peak is not None and ovation_peak >= ovation_threshold:
        # Use the best available Kp for the post text; OVATION itself is not Kp.
        kp_value = noaa_value if noaa_value is not None else yr_kp
        if kp_value is None:
            kp_value = 1.0  # Far North floor when only OVATION is available.
        return {
            "triggered": True,
            "source": "noaa_ovation",
            "kp_value": kp_value,
            "reason": (
                f"OVATION peak {ovation_peak:.1f} >= {ovation_threshold:.1f} "
                f"(kp {kp_value:.1f})"
            ),
        }
    return {
        "triggered": False,
        "source": "none",
        "kp_value": yr_kp if yr_kp is not None else noaa_value,
        "reason": "no source met the Kp/OVATION threshold",
    }


def write_log(
    log_dir: Path,
    entry: Dict[str, Any],
) -> Path:
    now = datetime.now(timezone.utc)
    directory = log_dir / now.strftime("%Y") / now.strftime("%m")
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{now.year}_{now.month:02d}.jsonl"
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
    return path


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--timeout", type=int, default=20)
    args = parser.parse_args(argv)

    config = load_config(Path(args.config))
    location = get_location(config)
    settings = get_settings(config)
    tz = get_timezone(location["time_zone"])

    print(
        f"🌍 YR.no {location['name']} ({location['yr_location_id']}) "
        f"[{location['time_zone']}]"
    )
    print(
        f"🌐 NOAA Kp: {settings['noaa_kp_url']}\n"
        f"🌠 NOAA OVATION: {settings['noaa_ovation_url']}"
    )

    errors: List[str] = []
    yr: Optional[Dict[str, Any]] = None
    noaa_kp: Optional[Dict[str, Any]] = None
    ovation: Optional[Dict[str, Any]] = None

    try:
        yr = fetch_yr_observations(
            location["yr_location_id"],
            tz,
            settings["yr_observations_url"],
            timeout=args.timeout,
        )
        print(
            f"  YR: kpIndex={yr['kp']} auroraValue={yr['aurora']} "
            f"condition={yr['condition']!r} interval={yr['interval_start']}..{yr['interval_end']} "
            f"(updated {yr['updated']})"
        )
    except Exception as exc:
        errors.append(f"YR: {exc}")
        print(f"  ⚠️ YR.no failed: {exc}")

    try:
        noaa_kp = fetch_noaa_kp(settings["noaa_kp_url"], timeout=args.timeout)
        age = noaa_kp["age_minutes"]
        age_text = f"{age:.0f}m" if age is not None else "unknown"
        print(
            f"  NOAA Kp: {noaa_kp['kp']:.2f} at {noaa_kp['time_tag']} "
            f"(age {age_text}, stale={noaa_kp['stale']})"
        )
    except Exception as exc:
        errors.append(f"NOAA Kp: {exc}")
        print(f"  ⚠️ NOAA Kp failed: {exc}")

    try:
        ovation = fetch_ovation(
            location["latitude"],
            location["longitude"],
            settings["north_window"],
            settings["lon_window"],
            settings["noaa_ovation_url"],
            timeout=args.timeout,
        )
        print(
            f"  OVATION: peak {ovation['peak']:.1f} "
            f"threshold {settings['ovation_threshold']:.1f} "
            f"band={ovation_band(ovation['peak'])} "
            f"window=lat {location['latitude']:.2f}-"
            f"{location['latitude'] + settings['north_window']:.2f}, "
            f"lon +/-{settings['lon_window']:.1f}, "
            f"points={ovation['points']}"
        )
    except Exception as exc:
        errors.append(f"OVATION: {exc}")
        print(f"  ⚠️ NOAA OVATION failed: {exc}")

    decision = decide(
        yr,
        noaa_kp,
        ovation,
        settings["min_kp"],
        settings["ovation_threshold"],
    )

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "location": {
            "id": location["yr_location_id"],
            "name": location["name"],
            "latitude": location["latitude"],
            "longitude": location["longitude"],
        },
        "settings": {
            "min_kp": settings["min_kp"],
            "ovation_threshold": settings["ovation_threshold"],
            "ovation_north_window": settings["north_window"],
            "ovation_lon_window": settings["lon_window"],
        },
        "yr": yr,
        "noaa_kp": noaa_kp,
        "ovation": ovation,
        "decision": decision,
        "errors": errors,
        "status": "ok" if not errors else "partial",
    }
    try:
        log_path = write_log(Path(config.get("data", {}).get("kp_log_dir", "kp_data")), entry)
        print(f"💾 KP log: {log_path}")
    except Exception as exc:
        print(f"⚠️ Could not write KP log: {exc}")

    if decision["triggered"]:
        print(f"✅ KP decision: TRIGGERED via {decision['source']} — {decision['reason']}")
        print(f"VALIDATED_KP={decision['kp_value']:.1f}")
        return 0
    print(f"🛑 KP decision: NO TRIGGER — {decision['reason']}")
    print("VALIDATED_KP=")
    if errors and yr is None and noaa_kp is None and ovation is None:
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())