"""Integration tests for the site-audit endpoints in audit_server.py (fake auditors, no network)."""

from __future__ import annotations

import json
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import audit_server  # noqa: E402
import batch  # noqa: E402

PAGES = [f"https://shop.test/products/p{i}" for i in range(4)] + ["https://shop.test/pages/about"]


def fake_runner(name: str):
    def run(url: str) -> dict[str, Any]:
        if name == "axe":
            return {"violation_count": 1, "passes": 3, "violations": [
                {"id": "color-contrast", "impact": "serious", "description": "Low contrast",
                 "tags": ["wcag143"], "nodes": 2, "help_url": ""}]}
        return {}
    return run


@pytest.fixture()
def server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("A11Y_AGENT_RUNS", str(tmp_path / "runs"))
    monkeypatch.setenv("A11Y_AGENT_WAVE_CREDITS", str(tmp_path / "credits.json"))
    monkeypatch.setattr(batch, "MIN_DELAY_SECONDS", 0)
    monkeypatch.setattr(audit_server, "expand_sitemap", lambda url: list(PAGES))
    monkeypatch.setattr(audit_server, "manager", batch.BatchManager(
        runners={t: fake_runner(t) for t in ("axe", "wave", "lighthouse")}, retry_wait=0))
    httpd = audit_server.ThreadingHTTPServer(("127.0.0.1", 0), audit_server.AuditHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def call(base: str, path: str, body: dict | None = None, origin: str | None = None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, method="POST" if body is not None else "GET")
    req.add_header("Content-Type", "application/json")
    if origin:
        req.add_header("Origin", origin)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def test_site_audit_from_sitemap(server: str) -> None:
    code, started = call(server, "/batch", {"sitemap_url": "https://shop.test/sitemap.xml",
                                            "tools": ["axe", "wave"], "sampled_per_template": 1,
                                            "delay_seconds": 0})
    assert code == 200, started
    assert started["pages_total"] == 5
    assert started["planned_requests"] == {"axe": 5, "wave": 2}  # one per page type
    run_id = started["run_id"]
    deadline = time.time() + 10
    while time.time() < deadline:
        code, st = call(server, f"/batch/{run_id}")
        if st["state"] != "running":
            break
        time.sleep(0.05)
    assert st["state"] == "finished" and st["pages_done"] == 5
    code, rep = call(server, f"/batch/{run_id}/report?top=5")
    assert code == 200 and rep["unique_issues"] >= 1
    assert rep["top_issues"][0]["rule"] == "color-contrast"
    assert Path(rep["files"]["issues"]).exists()


def test_errors_are_reported_plainly(server: str) -> None:
    assert call(server, "/batch", {"sitemap_url": "not a url"})[0] in (200, 400)
    code, body = call(server, "/batch", {"urls": [], "tools": ["axe"]})
    assert code == 400 and "URL" in body["error"]
    code, body = call(server, "/batch", {"urls": PAGES, "tools": ["nope"]})
    assert code == 400
    code, body = call(server, "/batch/../../etc")
    assert code in (400, 404)
    code, body = call(server, "/batch/unknown-run-20260101-000000")
    assert code == 400 and "No audit run" in body["error"]


def test_blocks_other_websites(server: str) -> None:
    code, body = call(server, "/batch", {"urls": PAGES}, origin="https://evil.example")
    assert code == 403
    code, _ = call(server, "/health", origin="https://evil.example")
    assert code == 403
    code, body = call(server, "/credits")
    assert code == 200 and body == {"credits_remaining": None}


def test_stop_endpoint(server: str) -> None:
    code, started = call(server, "/batch", {"urls": PAGES, "tools": ["axe"], "delay_seconds": 5})
    code, st = call(server, f"/batch/{started['run_id']}/stop", {})
    assert code == 200 and st["state"] in ("stopped", "running", "finished")


def test_french_messages(server: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(audit_server, "expand_sitemap", lambda url: [])
    code, body = call(server, "/batch", {"sitemap_url": "https://shop.test/sitemap.xml", "lang": "fr"})
    assert code == 400 and body["error"].startswith("Aucune page")


def test_pdf_endpoint(server: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from auditors import pdf_runner

    seen = []
    monkeypatch.setattr(pdf_runner, "check_pdf",
                        lambda url: seen.append(url) or {"source": url, "compliant": True})
    code, body = call(server, "/pdf", {"url": "https://shop.test/menu.pdf"})
    assert code == 200 and body["compliant"] is True and seen == ["https://shop.test/menu.pdf"]
    code, body = call(server, "/pdf", {"url": "/etc/passwd"})  # no local files from the page
    assert code == 400 and seen == ["https://shop.test/menu.pdf"]


def test_site_audit_can_skip_pdfs(server: str) -> None:
    code, started = call(server, "/batch", {"urls": PAGES, "tools": ["axe"], "delay_seconds": 0,
                                            "check_pdfs": False})
    assert code == 200 and "pdfs_found" not in started


def test_pdf_upload(server: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from auditors import pdf_runner

    monkeypatch.setattr(pdf_runner, "check_pdf_bytes",
                        lambda data, name: {"source": name, "bytes": len(data), "compliant": True})
    req = urllib.request.Request(server + "/pdf/upload", data=b"%PDF-1.7 test", method="POST")
    req.add_header("Content-Type", "application/pdf")
    req.add_header("X-File-Name", "Price%20List.pdf")
    with urllib.request.urlopen(req, timeout=10) as resp:
        body = json.loads(resp.read())
    assert body == {"source": "Price List.pdf", "bytes": 13, "compliant": True}
    bad = urllib.request.Request(server + "/pdf/upload", data=b"x", method="POST")
    bad.add_header("Origin", "https://evil.example")
    with pytest.raises(urllib.error.HTTPError) as err:
        urllib.request.urlopen(bad, timeout=10)
    assert err.value.code == 403


def test_serves_the_page(server: str) -> None:
    with urllib.request.urlopen(server + "/", timeout=10) as resp:
        body = resp.read().decode()
        assert resp.headers["Content-Type"].startswith("text/html")
    assert "<title" in body and "a11yagent-lang" in body


def test_csv_download_and_reveal(server: str, monkeypatch: pytest.MonkeyPatch) -> None:
    code, started = call(server, "/batch", {"urls": PAGES[:2], "tools": ["axe"], "delay_seconds": 0})
    run_id = started["run_id"]
    deadline = time.time() + 10
    while time.time() < deadline and call(server, f"/batch/{run_id}")[1]["state"] == "running":
        time.sleep(0.05)
    call(server, f"/batch/{run_id}/report")
    with urllib.request.urlopen(f"{server}/batch/{run_id}/files/issues.csv", timeout=10) as resp:
        assert 'filename="shop.test-issues.csv"' in resp.headers["Content-Disposition"]
        assert b"color-contrast" in resp.read()
    with pytest.raises(urllib.error.HTTPError) as err:
        urllib.request.urlopen(f"{server}/batch/{run_id}/files/config.json", timeout=10)
    assert err.value.code == 404
    opened = []
    monkeypatch.setattr(audit_server, "reveal_folder", lambda folder: opened.append(folder) or {})
    code, _ = call(server, f"/batch/{run_id}/reveal", {})
    assert code == 200 and opened and opened[0].name == run_id


def test_report_shows_wave_balance(server: str) -> None:
    from wave_credits import record

    record({"statistics": {"creditsremaining": 987}}, "https://shop.test/")
    code, started = call(server, "/batch", {"urls": PAGES[:1], "tools": ["axe", "wave"],
                                            "delay_seconds": 0})
    run_id = started["run_id"]
    deadline = time.time() + 10
    while time.time() < deadline and call(server, f"/batch/{run_id}")[1]["state"] == "running":
        time.sleep(0.05)
    assert call(server, f"/batch/{run_id}/report")[1]["wave_credits_remaining"] == 987


def test_serves_report_fonts(server: str) -> None:
    with urllib.request.urlopen(server + "/fonts/ibm-plex-sans-latin-400-normal.woff2", timeout=10) as resp:
        assert resp.headers["Content-Type"] == "font/woff2" and resp.read(4) == b"wOF2"
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(server + "/fonts/../audit_server.py", timeout=10)


def wait_for_job(base: str, job_id: str) -> dict:
    deadline = time.time() + 10
    while time.time() < deadline:
        code, job = call(base, f"/audit/{job_id}")
        assert code == 200
        if job["state"] != "running":
            return job
        time.sleep(0.05)
    raise AssertionError("the audit did not end")


def test_background_page_audit_with_rgaa(server: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from auditors import asqatasun_runner

    monkeypatch.setattr(asqatasun_runner, "run_asqatasun", lambda url: {"mark": 81.8, "url": url})
    code, started = call(server, "/audit", {"url": "https://shop.test/", "tools": ["asqatasun"],
                                            "background": True})
    assert code == 200
    job = wait_for_job(server, started["job_id"])
    assert job["state"] == "done" and job["result"]["asqatasun"]["mark"] == 81.8
    code, body = call(server, "/audit/unknown-job-0123456789")
    assert code == 400 and "Run it again" in body["error"]


def test_background_audit_reports_a_crash(server: str, monkeypatch: pytest.MonkeyPatch) -> None:
    def crash(url: str, tools: list[str]) -> dict:
        raise RuntimeError("no browser")

    monkeypatch.setattr(audit_server, "_audit_one", crash)
    _, started = call(server, "/audit", {"url": "https://shop.test/", "background": True})
    assert wait_for_job(server, started["job_id"]) == {
        "state": "failed", "error": "RuntimeError: no browser"}


def test_config_says_whether_asqatasun_is_set_up(server: str,
                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    from auditors import asqatasun_runner

    monkeypatch.setattr(asqatasun_runner, "configured", lambda: True)
    assert call(server, "/config") == (200, {"asqatasun": True, "shared": False})
