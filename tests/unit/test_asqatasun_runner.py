"""Unit tests for the Asqatasun runner (no server needed)."""

from __future__ import annotations

import json
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import batch  # noqa: E402
from auditors import asqatasun_runner as ar  # noqa: E402
from auditors import rgaa  # noqa: E402

CFG = {"url": "http://asqa.test:8080", "user": "me@example.com", "password": "pw",
       "contract_id": "1", "referential": "RGAA_4_1_2", "level": "AA"}

AUDIT_DONE = {
    "id": 7, "status": "COMPLETED", "referential": "RGAA_4_1_2", "referentialLevel": "AA",
    "subject": {"mark": 72.73, "grade": "E", "repartitionBySolutionType": [
        {"type": "PASSED", "number": 8}, {"type": "FAILED", "number": 3},
        {"type": "NEED_MORE_INFO", "number": 29}]},
}
TESTS_CSV = ('"Theme","Criteria","Test","https://a.test/"\n'
             "1,1,1,nc\n"
             "1,2,1,c\n"
             "3,2,1,nc\n")


def fake_server(answers, calls):
    """Return a _request stand-in that replays answers and records each call."""
    def fake(cfg, method, path, body=None):
        calls.append((method, path, body))
        return answers.pop(0)
    return fake


def test_not_configured(monkeypatch) -> None:
    monkeypatch.setattr(ar, "settings", lambda: {**CFG, "password": ""})
    assert "ASQATASUN_PASSWORD" in ar.run_asqatasun("https://a.test/")["error"]


def test_runs_polls_and_reads_failed_tests(monkeypatch) -> None:
    calls: list = []
    monkeypatch.setattr(ar, "settings", lambda: CFG)
    monkeypatch.setattr(ar, "_request", fake_server([
        ("application/json", "7"),
        ("application/json", json.dumps({"id": 7, "status": "PROCESSING"})),
        ("application/json", json.dumps(AUDIT_DONE)),
        ("text/csv", TESTS_CSV),
    ], calls))
    result = ar.run_asqatasun("https://a.test/", sleep=lambda s: None)
    assert calls[0] == ("POST", "/api/v0/audit/page/run", {
        "urls": ["https://a.test/"], "referential": "RGAA_4_1_2", "level": "AA",
        "contractId": 1, "tags": ["a11y-agent"]})
    assert calls[-1][1] == "/api/v0/audit/7/tests"
    assert result["audit_id"] == 7 and result["mark"] == 72.73
    assert result["counts"]["failed"] == 3 and result["counts"]["not_tested"] == 0
    assert [t["test"] for t in result["failed_tests"]] == ["1.1.1", "3.2.1"]
    assert result["failed_tests"][0]["title"].startswith("Chaque image (balise <img>")
    assert result["failed_tests"][0]["help_url"] == rgaa.TESTS_URL + "#1.1.1"


def test_audit_error_status(monkeypatch) -> None:
    monkeypatch.setattr(ar, "settings", lambda: CFG)
    monkeypatch.setattr(ar, "_request", fake_server([
        ("application/json", "9"),
        ("application/json", json.dumps({"id": 9, "status": "ERROR"})),
    ], []))
    assert "ERROR" in ar.run_asqatasun("https://a.test/")["error"]


def test_timeout(monkeypatch) -> None:
    monkeypatch.setattr(ar, "settings", lambda: CFG)
    pending = ("application/json", json.dumps({"id": 5, "status": "PENDING"}))
    monkeypatch.setattr(ar, "_request", fake_server([("application/json", "5")] + [pending] * 3,
                                                    []))
    ticks = iter([0.0, 1.0, ar.TIMEOUT_SECONDS + 1])
    result = ar.run_asqatasun("https://a.test/", sleep=lambda s: None, clock=lambda: next(ticks))
    assert "still PENDING" in result["error"] and result["audit_id"] == 5


def test_bad_login_hint(monkeypatch) -> None:
    monkeypatch.setattr(ar, "settings", lambda: CFG)

    def deny(*args, **kwargs):
        raise urllib.error.HTTPError("http://asqa.test", 401, "Unauthorized", None, None)

    monkeypatch.setattr(ar, "_request", deny)
    assert "ASQATASUN_PASSWORD" in ar.run_asqatasun("https://a.test/")["error"]


def test_failed_tests_from_json() -> None:
    rows = [{"theme": "Liens", "criterion": "6.1", "test": "6.1.1", "result": "FAILED"},
            {"theme": "Liens", "criterion": "6.2", "test": "6.2.1", "result": "PASSED"}]
    assert ar._failed_tests("application/json", json.dumps(rows)) == [
        {"test": "6.1.1", "criterion": "6.1", "theme": "Liens"}]


def test_batch_row_and_issues() -> None:
    record = {"url": "https://a.test/", "asqatasun": {
        "audit_id": 7, "mark": 72.73, "counts": {"failed": 2},
        "failed_tests": [{"test": "1.1.1", "criterion": "1.1", "theme": "Images"}]}}
    row = batch.page_row(record)
    assert row["asqatasun_mark"] == 72.73 and row["asqatasun_failed"] == 2
    assert row["asqatasun_audit_id"] == 7 and row["tools_run"] == "asqatasun"
    issues = batch.aggregate_issues([record])
    assert issues[0]["tool"] == "asqatasun" and issues[0]["rule"] == "1.1.1"
    assert "asqatasun" in batch.SAMPLED_TOOLS and batch.validate_tools(["asqatasun"])


def test_404_while_running_keeps_polling(monkeypatch) -> None:
    """Asqatasun 6 answers 404 for an audit until its results are saved."""
    monkeypatch.setattr(ar, "settings", lambda: CFG)
    answers = [("application/json", "2"), "404",
               ("application/json", json.dumps(AUDIT_DONE)), ("text/csv", TESTS_CSV)]

    def fake(cfg, method, path, body=None):
        answer = answers.pop(0)
        if answer == "404":
            raise urllib.error.HTTPError(path, 404, "", None, None)
        return answer

    monkeypatch.setattr(ar, "_request", fake)
    result = ar.run_asqatasun("https://a.test/", sleep=lambda s: None)
    assert result["mark"] == 72.73 and len(result["failed_tests"]) == 2


def test_failed_tests_from_asqatasun6_csv() -> None:
    """Asqatasun 6 sends theme, criterion and test numbers, then a result code per URL."""
    text = ('"Theme","Criteria","Test","https://example.com/"\n'
            "1,1,1,na\n1,1,5,pq\n3,2,1,nc\n8,3,1,c\n8,10,1,nc\n")
    assert ar._failed_tests("text/csv", text) == [
        {"test": "3.2.1", "criterion": "3.2", "theme": "3"},
        {"test": "8.10.1", "criterion": "8.10", "theme": "8"},
    ]
    assert ar._failed_tests("text/csv", '"Theme","Criteria","Test","u"\n1,1,1,c\n') == []


def test_issues_carry_rgaa_title_and_link() -> None:
    test = {"test": "6.1.1", "criterion": "6.1", "theme": "6",
            **rgaa.describe("RGAA_4_1_2", "6.1.1")}
    issue = batch.aggregate_issues([
        {"url": "https://a.test/", "asqatasun": {"failed_tests": [test]}}])[0]
    assert issue["rule"] == "6.1.1"
    assert issue["description"].startswith("Chaque lien texte vérifie-t-il")
    assert issue["help_url"].endswith("/methode/criteres-et-tests/#6.1.1")
    assert issue["wcag"] == "1.1.1; 2.4.4; 2.5.3"  # WCAG numbers, not RGAA's own
