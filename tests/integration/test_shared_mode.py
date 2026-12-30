"""Shared mode of audit_server.py: who gets in, and what each person can see and do."""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import audit_server  # noqa: E402
import shared_access  # noqa: E402
import shared_service  # noqa: E402
from test_audit_server import server  # noqa: E402,F401

HOST = "mac.tail1234.ts.net"
DAVE, KEVIN = "dave@example.com", "kevin@example.com"


@pytest.fixture()
def agent(server: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:  # noqa: F811
    env = tmp_path / "a11y_agent.env"
    env.write_text(f"A11Y_SHARED_USERS={DAVE}, Kevin@Example.com\nA11Y_SHARED_WAVE_USERS={DAVE}\n")
    monkeypatch.setattr(shared_access, "ENV_FILE", env)
    monkeypatch.setenv("A11Y_AGENT_SHARED", str(tmp_path / "shared"))
    monkeypatch.setattr(audit_server, "shared", True)
    monkeypatch.setattr(audit_server, "_people", {})
    return server


def ask(base: str, path: str, who: str | None = KEVIN, body: dict | None = None,
        host: str = HOST, **headers: str) -> tuple[int, dict | str]:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data)
    req.add_header("Host", host)
    if who:
        req.add_header("Tailscale-User-Login", who)
    for name, value in headers.items():
        req.add_header(name, value)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode()
    except urllib.error.HTTPError as exc:
        resp, raw = exc, exc.read().decode()
    return resp.status, json.loads(raw) if raw.startswith("{") else raw


def finished_run(base: str, who: str) -> str:
    code, run = ask(base, "/batch", who, {"urls": ["https://shop.test/a"], "check_pdfs": False,
                                          "delay_seconds": 0})
    assert code == 200, run
    for _ in range(100):
        if ask(base, f"/batch/{run['run_id']}", who)[1]["state"] == "finished":
            return run["run_id"]
        time.sleep(0.05)
    raise AssertionError("The run didn't finish.")


def test_only_listed_people_get_in(agent: str) -> None:
    assert ask(agent, "/config")[0] == 200
    assert ask(agent, "/config", "KEVIN@example.com")[0] == 200
    code, page = ask(agent, "/", "stranger@example.com")
    assert code == 403 and "stranger@example.com isn" in page
    assert ask(agent, "/batches", None)[0] == 403
    assert ask(agent, "/audit", "stranger@example.com", {"url": "https://a.test/"})[0] == 403


def test_nobody_gets_in_without_a_list(agent: str, monkeypatch: pytest.MonkeyPatch) -> None:
    shared_access.ENV_FILE.write_text("")
    assert ask(agent, "/config", DAVE)[0] == 403


def test_other_addresses_and_websites_are_refused(agent: str) -> None:
    assert ask(agent, "/config", host="127.0.0.1:5001")[0] == 403
    assert ask(agent, "/config", host="evil.example")[0] == 403
    for origin in ("https://evil.example", "null", "http://localhost"):
        assert ask(agent, "/config", Origin=origin)[0] == 403
    assert ask(agent, "/config", Origin=f"https://{HOST}")[0] == 200


def test_people_see_only_their_own_results(agent: str) -> None:
    run_id = finished_run(agent, KEVIN)
    assert [r["run_id"] for r in ask(agent, "/batches")[1]["runs"]] == [run_id]
    assert ask(agent, "/batches", DAVE)[1]["runs"] == []
    for path in ("", "/report", "/site-report.pdf", "/files/pages.csv"):
        assert ask(agent, f"/batch/{run_id}{path}", DAVE)[0] in (400, 404)
    for path in ("/stop", "/site-report"):
        assert ask(agent, f"/batch/{run_id}{path}", DAVE, {})[0] == 400
    assert ask(agent, f"/batch/{run_id}/files/pages.csv")[0] == 200


def test_folders_on_the_mac_stay_private(agent: str, tmp_path: Path) -> None:
    run_id = finished_run(agent, KEVIN)
    for path in (f"/batch/{run_id}", f"/batch/{run_id}/report", "/batches"):
        assert str(tmp_path) not in json.dumps(ask(agent, path)[1])
    assert ask(agent, f"/batch/{run_id}/reveal", body={})[0] == 404


def test_wave_is_only_for_listed_people(agent: str) -> None:
    body = {"urls": ["https://shop.test/a"], "tools": ["wave"], "check_pdfs": False}
    assert ask(agent, "/config")[1]["wave"] is False
    assert "WAVE" in ask(agent, "/batch", body=body)[1]["error"]
    assert "WAVE" in ask(agent, "/audit", body={**body, "url": "https://a.test/"})[1]["error"]
    assert ask(agent, "/config", DAVE)[1]["wave"] is True
    assert ask(agent, "/batch", DAVE, body)[0] == 200


def test_private_addresses_are_refused(agent: str) -> None:
    home = "http://192.168.4.206/"
    for path, body in (("/audit", {"url": home}), ("/pdf", {"url": home}),
                       ("/batch", {"urls": [home]}), ("/batch", {"sitemap_url": home})):
        code, answer = ask(agent, path, body=body)
        assert code == 400 and "private network" in answer["error"]


def test_a_person_can_only_run_two_page_audits_at_once(
        agent: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(audit_server, "_audit_one", lambda url, tools: time.sleep(1) or {})
    codes = [ask(agent, "/audit", body={"url": "https://a.test/"})[0] for _ in range(3)]
    assert codes == [200, 200, 409]
    assert ask(agent, "/audit", DAVE, {"url": "https://a.test/"})[0] == 200


def test_service_starts_the_shared_agent() -> None:
    job = shared_service.job()
    assert job["ProgramArguments"][-1] == "--shared" and job["KeepAlive"] and job["RunAtLoad"]
