"""Unit tests for the WAVE credit tracker."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import wave_credits  # noqa: E402


@pytest.fixture(autouse=True)
def credits_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "wave_credits.json"
    monkeypatch.setenv("A11Y_AGENT_WAVE_CREDITS", str(path))
    return path


def response(credits: object) -> dict:
    return {"status": {"success": True}, "statistics": {"creditsremaining": credits}}


def test_nothing_saved_yet() -> None:
    assert wave_credits.load() is None
    assert wave_credits.budget_warning(10) is None


def test_records_balance_and_estimates_cost() -> None:
    first = wave_credits.record(response(100), "https://a.test/")
    assert first["credits_remaining"] == 100 and first["credits_per_request"] is None
    second = wave_credits.record(response(98), "https://a.test/b")
    assert second["credits_remaining"] == 98
    assert second["credits_per_request"] == 2
    assert wave_credits.load()["checked_url"] == "https://a.test/b"


def test_top_up_keeps_previous_estimate() -> None:
    wave_credits.record(response(10))
    wave_credits.record(response(8))
    state = wave_credits.record(response(500))
    assert state["credits_remaining"] == 500 and state["credits_per_request"] == 2


@pytest.mark.parametrize("bad", [None, "12", True, {}])
def test_ignores_responses_without_a_number(bad: object, credits_file: Path) -> None:
    assert wave_credits.record(response(bad)) is None
    assert wave_credits.record({"error": "boom"}) is None
    assert not credits_file.exists()


def test_budget_warning_uses_cost_per_request() -> None:
    wave_credits.record(response(40))
    wave_credits.record(response(38))  # 2 credits per request
    assert wave_credits.budget_warning(19) is None  # 38 needed
    warning = wave_credits.budget_warning(20)  # 40 needed
    assert warning and "20 WAVE requests" in warning and "38" in warning
    assert wave_credits.budget_warning(0) is None


def test_other_report_types_keep_the_estimate() -> None:
    wave_credits.record(response(50))
    wave_credits.record(response(48))
    state = wave_credits.record(response(47), "https://example.com", update_cost=False)
    assert state["credits_remaining"] == 47 and state["credits_per_request"] == 2


def test_budget_warning_in_french() -> None:
    wave_credits.record(response(5))
    warning = wave_credits.budget_warning(10, lang="fr")
    assert warning and warning.startswith("Cet audit prévoit 10 requêtes WAVE")


def test_settle_ms_default_env_and_limits(monkeypatch) -> None:
    """The settling wait defaults to 2 s, follows A11Y_SETTLE_MS and stays within 0 to 10 s."""
    from auditors import settle

    monkeypatch.setattr("auditors.pdf_runner._env_file_value", lambda key: "")
    monkeypatch.delenv("A11Y_SETTLE_MS", raising=False)
    assert settle.settle_ms() == 2000
    for raw, expected in (("500", 500), ("0", 0), ("99999", 10000), ("-5", 0), ("soon", 2000)):
        monkeypatch.setenv("A11Y_SETTLE_MS", raw)
        assert settle.settle_ms() == expected


def test_wave_request_asks_for_the_settling_delay(monkeypatch) -> None:
    """WAVE gets evaldelay, so it waits for the page to settle like the other tools."""
    import io
    import json as _json

    from auditors import wave_runner

    seen = {}

    def fake_open(url, timeout=None, context=None):  # noqa: ANN001
        seen["url"] = url
        return io.BytesIO(_json.dumps({"status": {"success": True}}).encode())

    monkeypatch.setattr(wave_runner, "WAVE_API_KEY", "k")
    monkeypatch.setattr(wave_runner.urllib.request, "urlopen", fake_open)
    monkeypatch.setattr(wave_runner.wave_credits, "record", lambda *a, **k: None)
    monkeypatch.setenv("A11Y_SETTLE_MS", "1500")
    wave_runner.run_wave("https://example.com/")
    assert "evaldelay=1500" in seen["url"]
