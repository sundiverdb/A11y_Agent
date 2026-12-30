#!/usr/bin/env python3
"""Run an RGAA page audit on a self-hosted Asqatasun server through its REST API (v6).

Asqatasun runs its audits on its own server, so the page must be reachable from there.
Settings come from a11y_agent.env (or the environment):

    ASQATASUN_URL          server address, for example http://192.168.4.206:8080
    ASQATASUN_USER         an Asqatasun account email
    ASQATASUN_PASSWORD     that account's password
    ASQATASUN_CONTRACT_ID  the Asqatasun project (contract) to file audits under, default 1
    ASQATASUN_REFERENTIAL  RGAA_4_1_2 (default) or RGAA_4_0
    ASQATASUN_LEVEL        A, AA (default) or AAA
"""

from __future__ import annotations

import base64
import csv
import io
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from auditors import rgaa

API_PREFIX = "/api/v0/audit"
POLL_SECONDS = 5.0
TIMEOUT_SECONDS = 600.0
DONE = "COMPLETED"
FAILED = "ERROR"
SOLUTION_TYPES = ("PASSED", "FAILED", "NEED_MORE_INFO", "NOT_APPLICABLE", "NOT_TESTED")


def _load_env_file(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                env[key.strip()] = value.strip()
    except FileNotFoundError:
        pass
    return env


def settings() -> dict[str, str]:
    """Read the Asqatasun settings, a11y_agent.env first, then the environment."""
    env = _load_env_file(Path(__file__).parent.parent / "a11y_agent.env")

    def get(key: str, default: str = "") -> str:
        return env.get(key) or os.environ.get(key, default)

    return {
        "url": get("ASQATASUN_URL").rstrip("/"),
        "user": get("ASQATASUN_USER"),
        "password": get("ASQATASUN_PASSWORD"),
        "contract_id": get("ASQATASUN_CONTRACT_ID", "1"),
        "referential": get("ASQATASUN_REFERENTIAL", "RGAA_4_1_2"),
        "level": get("ASQATASUN_LEVEL", "AA"),
    }


def configured() -> bool:
    """Whether an Asqatasun server, user and password are all set."""
    cfg = settings()
    return bool(cfg["url"] and cfg["user"] and cfg["password"])


def _request(cfg: dict[str, str], method: str, path: str,
             body: dict[str, Any] | None = None) -> tuple[str, str]:
    """Send one authenticated request; return (content type, body text)."""
    token = base64.b64encode(f"{cfg['user']}:{cfg['password']}".encode()).decode()
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{cfg['url']}{path}", data=data, method=method, headers={
        "Authorization": f"Basic {token}", "Accept": "application/json, text/csv, */*",
        **({"Content-Type": "application/json"} if data else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.headers.get("Content-Type", ""), resp.read().decode("utf-8", "replace")


def _counts(subject: dict[str, Any]) -> dict[str, int]:
    found = {r.get("type"): r.get("number", 0)
             for r in subject.get("repartitionBySolutionType") or []}
    return {t.lower(): int(found.get(t, 0)) for t in SOLUTION_TYPES}


FAILED_CODES = {"nc", "f"}  # Asqatasun's CSV result codes for a failed test


def _failed_tests_csv(text: str) -> list[dict[str, str]] | None:
    """Read Asqatasun 6's CSV: Theme, Criteria, Test numbers, then one result column per URL.

    Results are short codes (c, nc, na, nt, pq); a test failed when any URL has nc.
    Returns None when the header is not that layout.
    """
    reader = csv.reader(io.StringIO(text))
    header = next(reader, [])
    if [h.strip().lower() for h in header[:3]] != ["theme", "criteria", "test"]:
        return None
    failed = []
    for row in reader:
        if len(row) < 4:
            continue
        theme, criterion, test = (c.strip() for c in row[:3])
        if any(code.strip().lower() in FAILED_CODES for code in row[3:]):
            failed.append({"test": f"{theme}.{criterion}.{test}",
                           "criterion": f"{theme}.{criterion}", "theme": theme})
    return failed


def _failed_tests(content_type: str, text: str) -> list[dict[str, str]]:
    """Pick the failed tests out of the /tests answer, which may be JSON or CSV."""
    rows: list[dict[str, Any]] = []
    if "json" in content_type or text.lstrip().startswith(("[", "{")):
        data = json.loads(text)
        rows = data if isinstance(data, list) else data.get("tests") or []
    else:
        found = _failed_tests_csv(text)
        if found is not None:
            return found
        rows = list(csv.DictReader(io.StringIO(text)))
    failed = []
    for row in rows:
        lower = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
        result = str(lower.get("result") or lower.get("testsolution") or "").upper()
        if result != "FAILED":
            continue
        failed.append({
            "test": str(lower.get("test") or lower.get("label") or ""),
            "criterion": str(lower.get("criteria") or lower.get("criterion") or ""),
            "theme": str(lower.get("theme") or ""),
        })
    return failed


def run_asqatasun(url: str, sleep: Callable[[float], None] = time.sleep,
                  clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Audit one page with Asqatasun and wait for the result (up to 10 minutes)."""
    cfg = settings()
    missing = [k for k in ("ASQATASUN_URL", "ASQATASUN_USER", "ASQATASUN_PASSWORD")
               if not cfg[k.split("_", 1)[1].lower()]]
    if missing:
        return {"error": (f"Asqatasun is not configured: add {', '.join(missing)} to "
                          "a11y_agent.env (see .env.example).")}
    try:
        contract_id = int(cfg["contract_id"])
    except ValueError:
        return {"error": f"ASQATASUN_CONTRACT_ID must be a number, got {cfg['contract_id']!r}."}

    try:
        _, text = _request(cfg, "POST", f"{API_PREFIX}/page/run", {
            "urls": [url], "referential": cfg["referential"], "level": cfg["level"],
            "contractId": contract_id, "tags": ["a11y-agent"],
        })
        audit_id = int(json.loads(text))
        deadline = clock() + TIMEOUT_SECONDS
        while True:
            try:
                _, text = _request(cfg, "GET", f"{API_PREFIX}/{audit_id}")
                audit = json.loads(text)
                status = audit.get("status", "")
            except urllib.error.HTTPError as exc:
                # Asqatasun answers 404 for an audit until its results are saved.
                if exc.code != 404:
                    raise
                audit, status = {}, "PENDING"
            if status in (DONE, FAILED):
                break
            if clock() >= deadline:
                return {"error": f"Asqatasun audit {audit_id} still {status} after "
                                 f"{int(TIMEOUT_SECONDS)} s.", "audit_id": audit_id}
            sleep(POLL_SECONDS)
        if status == FAILED:
            return {"error": f"Asqatasun audit {audit_id} ended in ERROR (could the server "
                             "load the page?).", "audit_id": audit_id}
        subject = audit.get("subject") or {}
        result: dict[str, Any] = {
            "audit_id": audit_id,
            "referential": audit.get("referential", cfg["referential"]),
            "level": audit.get("referentialLevel", cfg["level"]),
            "mark": subject.get("mark"),
            "grade": subject.get("grade"),
            "counts": _counts(subject),
        }
        try:
            failed = _failed_tests(*_request(cfg, "GET", f"{API_PREFIX}/{audit_id}/tests"))
            result["failed_tests"] = [
                {**t, **rgaa.describe(result["referential"], t["test"])} for t in failed]
        except (urllib.error.URLError, ValueError, csv.Error) as exc:
            result["failed_tests"] = []
            result["tests_error"] = f"Could not read the test list: {exc}"
        return result
    except urllib.error.HTTPError as exc:
        hint = " Check ASQATASUN_USER and ASQATASUN_PASSWORD." if exc.code == 401 else ""
        reason = f" {exc.reason}" if exc.reason else ""
        return {"error": f"Asqatasun API HTTP {exc.code}{reason}.{hint}"}
    except urllib.error.URLError as exc:
        return {"error": f"Could not reach Asqatasun at {cfg['url']}: {exc.reason}"}
    except (ValueError, TypeError) as exc:
        return {"error": f"Unexpected answer from Asqatasun: {exc}"}
