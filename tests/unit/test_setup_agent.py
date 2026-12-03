"""Unit tests for first-run setup (no installs happen)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import setup_agent  # noqa: E402


def test_plan_first_run_does_everything() -> None:
    assert setup_agent.plan({}, venv_ok=False, req_hash="a") == ["venv", "packages", "browser"]


def test_plan_nothing_when_up_to_date() -> None:
    assert setup_agent.plan({"requirements": "a", "chromium": True}, True, "a") == []


def test_plan_reinstalls_packages_after_an_update() -> None:
    assert setup_agent.plan({"requirements": "old", "chromium": True}, True, "new") == ["packages"]


def test_plan_finishes_an_interrupted_browser_download() -> None:
    assert setup_agent.plan({"requirements": "a"}, True, "a") == ["browser"]


def test_env_file_made_once(tmp_path: Path) -> None:
    (tmp_path / ".env.example").write_text("WAVE_API_KEY=\n")
    assert setup_agent.make_env_file(tmp_path) is True
    (tmp_path / "a11y_agent.env").write_text("WAVE_API_KEY=secret\n")
    assert setup_agent.make_env_file(tmp_path) is False
    assert "secret" in (tmp_path / "a11y_agent.env").read_text()


def test_venv_python_path() -> None:
    path = setup_agent.venv_python(Path("v"))
    assert path.name in ("python", "python.exe")


def test_old_python_is_refused(monkeypatch, capsys) -> None:
    monkeypatch.setattr(setup_agent.sys, "version_info", (3, 9, 6))
    assert setup_agent.main() == 2
    assert "python.org" in capsys.readouterr().out
