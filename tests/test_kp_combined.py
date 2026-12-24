from datetime import datetime, timedelta, timezone

import pytest

import src.kp_combined as kp
import src.main as main


def test_compute_ovation_peak_uses_location_window():
    coordinates = [
        [15.0, 69.0, 1.0],      # inside
        [16.0, 70.0, 25.0],     # inside, highest
        [16.0, 74.0, 100.0],    # too far north
        [20.0, 70.0, 999.0],    # too far east
        [16.0, 68.0, 999.0],    # too far south
    ]
    assert kp.compute_ovation_peak(
        coordinates, 69.27262, 15.95544, north_window=4, lon_window=2
    ) == 25.0


def test_compute_ovation_peak_ignores_invalid_points():
    coordinates = [[16.0, 70.0, "bad"], [16.0, 70.0, 3.0]]
    assert kp.compute_ovation_peak(coordinates, 69.0, 16.0) == 3.0


def test_decide_prefers_yr_kp():
    decision = kp.decide(
        {"kp": 3.0},
        {"kp": 4.67, "stale": False},
        {"peak": 5.0},
        min_kp=3.0,
        ovation_threshold=20.0,
    )
    assert decision["triggered"] is True
    assert decision["source"] == "yr"
    assert decision["kp_value"] == 3.0


def test_decide_falls_back_to_noaa_kp():
    decision = kp.decide(
        {"kp": 2.0},
        {"kp": 4.67, "stale": False},
        {"peak": 5.0},
        min_kp=3.0,
        ovation_threshold=20.0,
    )
    assert decision["triggered"] is True
    assert decision["source"] == "noaa_kp"
    assert decision["kp_value"] == 4.67


def test_decide_ovation_trigger_uses_latest_kp():
    decision = kp.decide(
        {"kp": 2.0},
        {"kp": 2.0, "stale": False},
        {"peak": 30.0},
        min_kp=3.0,
        ovation_threshold=20.0,
    )
    assert decision["triggered"] is True
    assert decision["source"] == "noaa_ovation"
    assert decision["kp_value"] == 2.0


def test_decide_ovation_without_kp_uses_far_north_floor():
    decision = kp.decide(
        None,
        None,
        {"peak": 30.0},
        min_kp=3.0,
        ovation_threshold=20.0,
    )
    assert decision["triggered"] is True
    assert decision["source"] == "noaa_ovation"
    assert decision["kp_value"] == 1.0


def test_decide_no_trigger():
    decision = kp.decide(
        {"kp": 2.0},
        {"kp": 2.0, "stale": False},
        {"peak": 5.0},
        min_kp=3.0,
        ovation_threshold=20.0,
    )
    assert decision["triggered"] is False
    assert decision["source"] == "none"


def test_decide_ignores_stale_noaa_kp():
    decision = kp.decide(
        {"kp": 2.0},
        {"kp": 9.0, "stale": True},
        {"peak": 5.0},
        min_kp=3.0,
        ovation_threshold=20.0,
    )
    assert decision["triggered"] is False


def test_fetch_yr_observations_picks_current_interval(monkeypatch):
    tz = timezone(timedelta(hours=1))
    now = datetime.now(tz)
    current_start = now - timedelta(minutes=30)
    current_end = now + timedelta(minutes=30)
    payload = {
        "auroraForecast": {
            "updated": "2026-12-24T09:00:00+01:00",
            "shortIntervals": [
                {
                    "start": (current_start - timedelta(hours=1)).isoformat(),
                    "end": current_start.isoformat(),
                    "kpIndex": 1,
                    "auroraValue": 0.0,
                    "condition": {"text": "old"},
                },
                {
                    "start": current_start.isoformat(),
                    "end": current_end.isoformat(),
                    "kpIndex": 3,
                    "auroraValue": 0.5,
                    "condition": {"text": "Lav aktivitet"},
                },
                {
                    "start": current_end.isoformat(),
                    "end": (current_end + timedelta(hours=1)).isoformat(),
                    "kpIndex": 4,
                    "auroraValue": 0.9,
                    "condition": {"text": "next"},
                },
            ],
        }
    }
    monkeypatch.setattr(kp, "fetch_json", lambda *args, **kwargs: payload)
    result = kp.fetch_yr_observations(
        "1-299384",
        tz,
        "https://www.yr.no/api/v0/locations/{location_id}/auroraobservations?language=nb",
    )
    assert result["kp"] == 3.0
    assert result["aurora"] == 0.5
    assert result["condition"] == "Lav aktivitet"


def test_fetch_current_kp_reads_noaa_kp_key(monkeypatch):
    class Response:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return [{"time_tag": "2026-12-24T06:00:00", "Kp": 4.67}]

    monkeypatch.setattr(main.requests, "get", lambda *args, **kwargs: Response())
    assert main.fetch_current_kp() == 4.67