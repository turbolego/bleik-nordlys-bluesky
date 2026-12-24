from pathlib import Path

import pytest
from PIL import Image

import src.main as main


@pytest.mark.parametrize(("response", "expected"), [("yes", "yes"), ("No.", "no")])
def test_ask_ai_if_aurora_uses_copilot_cli(monkeypatch, tmp_path, response, expected):
    image_path = tmp_path / "aurora.jpg"
    image_path.write_bytes(b"image")
    monkeypatch.setenv("GH_TOKEN", "dummy-token")
    monkeypatch.setattr(main.shutil, "which", lambda command: "/usr/bin/copilot")

    def fake_run(command, **kwargs):
        assert command[:3] == ["copilot", "--model", "auto"]
        assert command[command.index("--attachment") + 1] == str(image_path)
        assert kwargs["env"]["GH_TOKEN"] == "dummy-token"
        assert kwargs["timeout"] == 60
        return main.subprocess.CompletedProcess(command, 0, response, "")

    monkeypatch.setattr(main.subprocess, "run", fake_run)

    assert main.ask_ai_if_aurora(image_path, "TestLoc") == expected


def test_ask_ai_if_aurora_includes_negative_example(monkeypatch, tmp_path):
    image_path = tmp_path / "candidate.jpg"
    image_path.write_bytes(b"image")
    negative_path = tmp_path / "negative.jpg"
    negative_path.write_bytes(b"image")
    monkeypatch.setenv("GH_TOKEN", "dummy-token")
    monkeypatch.setattr(main.shutil, "which", lambda command: "/usr/bin/copilot")

    def fake_run(command, **kwargs):
        assert command[:3] == ["copilot", "--model", "auto"]
        attachments = [
            command[i + 1] for i, arg in enumerate(command) if arg == "--attachment"
        ]
        assert attachments == [str(image_path), str(negative_path)]
        prompt = command[command.index("-p") + 1]
        assert "image 1" in prompt.lower()
        assert "image 2" in prompt.lower()
        assert "negative example" in prompt.lower()
        assert kwargs["env"]["GH_TOKEN"] == "dummy-token"
        assert kwargs["timeout"] == 60
        return main.subprocess.CompletedProcess(command, 0, "no", "")

    monkeypatch.setattr(main.subprocess, "run", fake_run)

    assert main.ask_ai_if_aurora(image_path, "TestLoc", negative_path) == "no"


def test_negative_example_asset_exists():
    assert main.NEGATIVE_EXAMPLE_IMAGE.exists()
    assert main.NEGATIVE_EXAMPLE_IMAGE.stat().st_size > 0
    with Image.open(main.NEGATIVE_EXAMPLE_IMAGE) as img:
        assert img.width > 0 and img.height > 0


def test_ask_ai_if_aurora_without_token_skips_cli(monkeypatch, tmp_path):
    image_path = tmp_path / "aurora.jpg"
    image_path.write_bytes(b"image")
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("COPILOT_PAT", raising=False)
    monkeypatch.setattr(main.shutil, "which", lambda command: "/usr/bin/copilot")
    monkeypatch.setattr(
        main.subprocess, "run",
        lambda *args, **kwargs: pytest.fail("Copilot CLI should not run without a token"),
    )

    assert main.ask_ai_if_aurora(image_path, "TestLoc") is None


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://kho.unis.no/upload/Alomar.jpg", True),
        (
            "https://images.weserv.nl/?url=https%3A%2F%2Fkho.unis.no%2Fupload%2FAlomar.jpg",
            True,
        ),
        ("https://www.yr.no/webcams/2/600/trolltinden.jpg", False),
    ],
)
def test_is_alomar_url(url, expected):
    assert main.is_alomar_url(url) is expected


def test_negative_image_only_for_alomar(monkeypatch, tmp_path):
    negative = tmp_path / "negative.jpg"
    negative.write_bytes(b"image")
    monkeypatch.setattr(main, "NEGATIVE_EXAMPLE_IMAGE", negative)

    alomar = "https://kho.unis.no/upload/Alomar.jpg"
    proxy = "https://images.weserv.nl/?url=https%3A%2F%2Fkho.unis.no%2Fupload%2FAlomar.jpg"
    trolltinden = "https://www.yr.no/webcams/2/600/trolltinden.jpg"

    assert main.get_negative_image_for_url(alomar) == negative
    assert main.get_negative_image_for_url(proxy) == negative
    assert main.get_negative_image_for_url(trolltinden) is None
