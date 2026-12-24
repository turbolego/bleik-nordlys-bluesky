from pathlib import Path
import json

import pytest

import src.main as main


class FakeResponse:
    def __init__(self, status_code: int, content: bytes = b"", content_type: str = "image/jpeg"):
        self.status_code = status_code
        self._content = content
        self.headers = {"Content-Type": content_type}

    def iter_content(self, chunk_size: int = 1024):
        for offset in range(0, len(self._content), chunk_size):
            yield self._content[offset:offset + chunk_size]


def test_download_image_retries_then_falls_back_to_proxy(monkeypatch, tmp_path):
    dest = tmp_path / "cam.jpg"
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        if url.startswith("https://kho.unis.no/upload/Alomar.jpg"):
            return FakeResponse(503, b"unavailable")
        if url.startswith("https://images.weserv.nl/"):
            return FakeResponse(200, b"proxy-image")
        raise AssertionError(f"unexpected URL: {url}")

    monkeypatch.setattr(main.requests, "get", fake_get)
    monkeypatch.setattr(main.time, "sleep", lambda seconds: None)

    assert main.download_image("https://kho.unis.no/upload/Alomar.jpg", dest) is True
    assert dest.read_bytes() == b"proxy-image"
    assert len(calls) == 4  # 3 direct attempts + 1 proxy attempt
    assert not (tmp_path / "cam.jpg.part").exists()


def test_download_image_returns_false_without_writing_output(monkeypatch, tmp_path):
    dest = tmp_path / "cam.jpg"

    def fake_get(url, **kwargs):
        raise main.requests.ConnectionError("blocked")

    monkeypatch.setattr(main.requests, "get", fake_get)
    monkeypatch.setattr(main.time, "sleep", lambda seconds: None)

    assert main.download_image(
        "https://kho.unis.no/upload/Alomar.jpg", dest, use_proxy=False
    ) is False
    assert not dest.exists()
    assert not (tmp_path / "cam.jpg.part").exists()


def test_download_image_success_direct(monkeypatch, tmp_path):
    dest = tmp_path / "cam.jpg"
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        return FakeResponse(200, b"direct-image")

    monkeypatch.setattr(main.requests, "get", fake_get)
    monkeypatch.setattr(main.time, "sleep", lambda seconds: None)

    assert main.download_image("https://kho.unis.no/upload/Alomar.jpg", dest) is True
    assert dest.read_bytes() == b"direct-image"
    assert len(calls) == 1


def test_download_image_alomar_proxy_only_skips_direct(monkeypatch, tmp_path):
    dest = tmp_path / "cam.jpg"
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        if url.startswith("https://images.weserv.nl/"):
            return FakeResponse(200, b"proxy-image")
        raise AssertionError(f"direct request should not happen: {url}")

    monkeypatch.setattr(main.requests, "get", fake_get)
    monkeypatch.setattr(main.time, "sleep", lambda seconds: None)

    assert main.download_image(main.ALOMAR_IMAGE_URL, dest, proxy_only=True) is True
    assert dest.read_bytes() == b"proxy-image"
    assert len(calls) == 1
    assert calls[0].startswith(
        "https://images.weserv.nl/?url=https%3A%2F%2Fkho.unis.no%2Fupload%2FAlomar.jpg"
    )


def test_trolltinden_uses_no_jpg_url():
    expected = "https://www.yr.no/webcams/2/600/trolltinden"
    for path in ("webcam_locations.json", "webcam_locations.example.json"):
        data = json.loads(Path(path).read_text())
        trolltinden = next(
            cam for cam in data["webcams"] if "Trolltinden" in cam["place"]
        )
        assert trolltinden["urls"] == [expected]