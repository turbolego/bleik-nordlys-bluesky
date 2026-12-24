import pytest

import src.main as main


@pytest.mark.parametrize("value,expected", [
    ("true", True),
    ("1", True),
    ("yes", True),
    ("on", True),
    ("false", False),
    ("0", False),
    ("", False),
])
def test_is_debug_mode(monkeypatch, value, expected):
    monkeypatch.setenv("DEBUG_MODE", value)
    assert main.is_debug_mode() is expected


def test_debug_mode_never_posts():
    assert main.should_post_ai_answer("yes", False) is True
    assert main.should_post_ai_answer("yes", True) is False
    assert main.should_post_ai_answer("no", False) is False
    assert main.should_post_ai_answer(None, False) is False


def test_copilot_preflight_success(monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "dummy-token")
    monkeypatch.setattr(main.shutil, "which", lambda command: "/usr/bin/copilot")

    class Result:
        returncode = 0
        stdout = "OK"
        stderr = ""

    monkeypatch.setattr(main.subprocess, "run", lambda *args, **kwargs: Result())
    assert main.copilot_preflight() is True


def test_copilot_preflight_failure(monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "dummy-token")
    monkeypatch.setattr(main.shutil, "which", lambda command: "/usr/bin/copilot")

    class Result:
        returncode = 1
        stdout = ""
        stderr = "bad token"

    monkeypatch.setattr(main.subprocess, "run", lambda *args, **kwargs: Result())
    assert main.copilot_preflight() is False


def test_copilot_preflight_without_token(monkeypatch):
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("COPILOT_PAT", raising=False)
    assert main.copilot_preflight() is False