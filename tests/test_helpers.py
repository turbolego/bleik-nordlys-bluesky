import base64
import io

from PIL import Image

import src.main as main


def test_get_image_data_url_resizes_and_encodes(tmp_path):
    img = Image.new("RGB", (1200, 800), (10, 120, 20))
    path = tmp_path / "aurora.jpg"
    img.save(path)

    url = main.get_image_data_url(path, max_size=(800, 600), quality=85)

    assert url is not None
    assert url.startswith("data:image/jpeg;base64,")
    raw = base64.b64decode(url.split(",", 1)[1])
    out = Image.open(io.BytesIO(raw))
    assert out.format == "JPEG"
    assert out.size[0] <= 800
    assert out.size[1] <= 600


def test_get_image_data_url_missing_file_returns_none(tmp_path):
    assert main.get_image_data_url(tmp_path / "missing.jpg") is None


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


def test_fetch_current_kp_reads_latest_entry(monkeypatch):
    payload = [
        {"time_tag": "2026-12-23T00:00:00Z", "kp_index": 1},
        {"time_tag": "2026-12-23T03:00:00Z", "kp_index": 3},
    ]
    monkeypatch.setattr(main.requests, "get", lambda *args, **kwargs: FakeResponse(payload))
    assert main.fetch_current_kp() == 3.0


def test_fetch_current_kp_parses_noaa_product_strings(monkeypatch):
    payload = [{"time_tag": "2026-12-23T00:00:00Z", "kp_index": "4-"}]
    monkeypatch.setattr(main.requests, "get", lambda *args, **kwargs: FakeResponse(payload))
    assert main.fetch_current_kp() == 4.0


def test_fetch_current_kp_returns_none_on_failure(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("no network")

    monkeypatch.setattr(main.requests, "get", boom)
    assert main.fetch_current_kp() is None