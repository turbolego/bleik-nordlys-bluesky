from datetime import datetime, timezone

import src.main as main


ALOMAR_OCR = (
    "ALOMAR23.12.26 07:25:22UT E=1000.0ms T=18℃ G=300 N=5 NW NE "
    "W SW SE SUN(-10.0,132.4) N69°1760.0\" Z=378m E16°0'36.0\""
)
TROLLTINDEN_OCR = "TrolltindenpaAndoya（motvest)2026-12-24kl11:48"


def test_parse_alomar_timestamp_utc():
    parsed = main.parse_burnt_in_timestamp(ALOMAR_OCR)
    assert parsed == datetime(2026, 12, 23, 7, 25, 22, tzinfo=timezone.utc)


def test_parse_trolltinden_local_timestamp():
    parsed = main.parse_burnt_in_timestamp(TROLLTINDEN_OCR)
    assert parsed is not None
    assert parsed.astimezone(timezone.utc) == datetime(
        2026, 12, 24, 10, 48, tzinfo=timezone.utc
    )


def test_parse_missing_timestamp():
    assert main.parse_burnt_in_timestamp("ALOMAR no timestamp here") is None


def test_image_freshness_threshold():
    now = datetime(2026, 12, 24, 11, 0, tzinfo=timezone.utc)
    troll = main.parse_burnt_in_timestamp(TROLLTINDEN_OCR)
    alomar = main.parse_burnt_in_timestamp(ALOMAR_OCR)
    assert troll is not None
    assert alomar is not None

    assert main.image_age_minutes(troll, now) == 12.0
    assert main.is_image_fresh(troll, 15, now) is True
    assert main.image_age_minutes(alomar, now) > 15
    assert main.is_image_fresh(alomar, 15, now) is False


def test_read_image_timestamp_uses_ocr(monkeypatch, tmp_path):
    image_path = tmp_path / "cam.jpg"
    image_path.write_bytes(b"image")
    monkeypatch.setattr(main, "ocr_image_text", lambda path: ALOMAR_OCR)

    assert main.read_image_timestamp(image_path) == datetime(
        2026, 12, 23, 7, 25, 22, tzinfo=timezone.utc
    )


def test_read_image_timestamp_trolltinden(monkeypatch, tmp_path):
    image_path = tmp_path / "trolltinden.jpg"
    image_path.write_bytes(b"image")
    monkeypatch.setattr(main, "ocr_image_text", lambda path: TROLLTINDEN_OCR)

    parsed = main.read_image_timestamp(image_path)
    assert parsed is not None
    assert parsed.astimezone(timezone.utc) == datetime(
        2026, 12, 24, 10, 48, tzinfo=timezone.utc
    )


def test_read_image_timestamp_without_ocr_text(monkeypatch, tmp_path):
    image_path = tmp_path / "cam.jpg"
    image_path.write_bytes(b"image")
    monkeypatch.setattr(main, "ocr_image_text", lambda path: None)

    assert main.read_image_timestamp(image_path) is None