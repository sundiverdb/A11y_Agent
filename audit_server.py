#!/usr/bin/env python3
"""audit_server.py — Local server behind a11yagent.html.

Usage:
    python audit_server.py

Endpoints:
    POST /audit                 {"url": "...", "tools": ["axe", "lighthouse", "wave"]}
                                Audit one page and return each tool's results. Tools: axe,
                                lighthouse, wave, asqatasun (RGAA). With "background": true it
                                returns {"job_id": "..."} at once, because an RGAA audit can take
                                longer than a browser waits for an answer.
    GET  /audit/<job_id>        {"state": "running"}, or {"state": "done", "result": {...}}, or
                                {"state": "failed", "error": "..."}.
    GET  /config                Which optional tools are set up, and whether the agent is shared.
    GET  /batches               The newest site audits, for finding earlier results again.
    POST /batch                 {"sitemap_url": "..."} or {"urls": [...]},
                                plus optional "tools" and "sampled_per_template"
                                (1 = WAVE and Lighthouse on one page per page type, 0 = all pages),
                                "check_pdfs" (default true: check the PDFs the pages link to,
                                with veraPDF), and "lang": "fr" for French messages.
                                Starts a background site audit and returns its run ID.
    POST /pdf                   {"url": "https://.../file.pdf"}
                                Check one PDF with veraPDF (PDF/UA-1).
    POST /pdf/upload            The PDF's bytes as the body (Content-Type: application/pdf),
                                and its file name in an X-File-Name header (URL-encoded).
                                Check a PDF chosen on this computer.
    GET  /batch/<run_id>        Progress of a site audit.
    GET  /batch/<run_id>/report Summary of a site audit; also writes pages.csv and issues.csv.
    POST /batch/<run_id>/stop   Stop a site audit after its current page.
    GET  /batch/<run_id>/files/<name>
                                Download pages.csv, issues.csv or documents.csv.
    GET  /batch/<run_id>/site-report.pdf?lang=en
                                Download the site report PDF made by POST .../site-report.
    POST /batch/<run_id>/reveal Open the run's results folder in Finder or File Explorer.
    POST /batch/<run_id>/site-report
                                {"lang": "en" or "fr", "client_name": "...", "client_logo":
                                "data:image/...", "open": true}. Write the site report PDF (one
                                finding per issue, with pages, code and a screenshot) into the
                                run's folder, open it if asked, and return its path.
    GET  /credits               Last known WAVE credit balance (free; no WAVE request).
    GET  /                      The a11yagent.html page itself, so it works in every browser
                                (Safari blocks pages opened from a file from calling this server).
    GET  /health                {"status": "ok", "shared": false}

Shared mode (python audit_server.py --shared) serves several people through Tailscale Serve.
Only the logins in A11Y_SHARED_USERS get in, each person sees only their own results, WAVE is
off unless A11Y_SHARED_WAVE_USERS lists the person, and private network addresses are refused.
"""

from __future__ import annotations

import html
import json
import re
import secrets
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

import netguard
import shared_access
import wave_credits
from batch import BatchManager, expand_sitemap, validate_tools, validate_url
from origins import origin_allowed

from pathlib import Path

PAGE = Path(__file__).resolve().parent / "a11yagent.html"
HOST = "127.0.0.1"
PORT = 5001
MAX_BODY_BYTES = 1_000_000
MAX_REPORT_BODY_BYTES = 8_000_000  # a site report request can carry the client's logo
MAX_PDF_UPLOAD_BYTES = 100_000_000
_RUN_PATH = re.compile(r"^/batch/([^/]+)(/report|/stop|/reveal|/site-report|/site-report\.pdf)?$")
_JOB_PATH = re.compile(r"^/audit/([A-Za-z0-9_-]{16,64})$")
MAX_JOBS = 50  # finished one-page audits kept in memory
MAX_RUNNING_SHARED = 2  # one-page audits a person can run at once on a shared agent
MAX_LISTED_RUNS = 20
_FILE_PATH = re.compile(r"^/batch/([^/]+)/files/(pages|issues|documents)\.csv$")

manager = BatchManager()
shared = False  # set by --shared
_people: dict[str, tuple[BatchManager, "AuditJobs"]] = {}
_people_lock = threading.Lock()


def workspace(person: shared_access.Person | None) -> tuple[BatchManager, AuditJobs]:
    """The site audits and one-page audits that belong to a person (None: not shared)."""
    if person is None:
        return manager, jobs
    with _people_lock:
        if person.login not in _people:
            _people[person.login] = (
                BatchManager(manager.runners, manager.retry_wait, person.folder),
                AuditJobs(MAX_RUNNING_SHARED))
        return _people[person.login]


def check_shared_request(person: shared_access.Person | None, urls: list[str],
                         tools: list[str]) -> None:
    """On a shared agent, refuse WAVE for people not listed for it, and private addresses."""
    if person is None:
        return
    if "wave" in tools and not person.wave:
        raise ValueError("WAVE isn't turned on for you here, because it uses the owner's paid "
                         "credits. Uncheck WAVE and try again.")
    netguard.check_urls(urls)


def without_paths(data: dict, person: shared_access.Person | None) -> dict:
    """Leave this computer's folder names out of what other people see."""
    if person is None:
        return data
    data = {k: v for k, v in data.items() if k != "output_folder"}
    if isinstance(data.get("files"), dict):
        data["files"] = {k: f"{k}.csv" for k in data["files"]}
    return data


def _audit_one(url: str, tools: list[str]) -> dict:
    results: dict = {"url": url}
    if "axe" in tools:
        try:
            from auditors.axe_runner import run_axe
            results["axe"] = run_axe(url, screenshots=True, easy_checks=True)
        except ImportError:
            results["axe"] = {
                "error": "playwright not installed — run: pip install playwright && playwright install chromium"
            }
    if "lighthouse" in tools:
        from auditors.lighthouse_runner import run_lighthouse
        results["lighthouse"] = run_lighthouse(url)
    if "wave" in tools:
        from auditors.wave_runner import run_wave
        results["wave"] = run_wave(url)
    if "asqatasun" in tools:
        from auditors.asqatasun_runner import run_asqatasun
        results["asqatasun"] = run_asqatasun(url)
    return results


class AuditJobs:
    """One-page audits running in the background, polled by the page."""

    def __init__(self, max_running: int = 0) -> None:
        """Start with no jobs. max_running limits how many go at once (0: no limit)."""
        self.max_running = max_running
        self.jobs: dict[str, dict] = {}
        self.lock = threading.Lock()

    def start(self, url: str, tools: list[str]) -> dict:
        """Begin an audit and return its job ID."""
        job_id = secrets.token_urlsafe(16)
        job: dict = {"state": "running"}
        with self.lock:
            running = sum(j["state"] == "running" for j in self.jobs.values())
            if self.max_running and running >= self.max_running:
                raise RuntimeError("You already have audits running. Wait for one to finish.")
            done = [k for k, j in self.jobs.items() if j["state"] != "running"]
            for old in done[:max(0, len(self.jobs) + 1 - MAX_JOBS)]:
                del self.jobs[old]
            self.jobs[job_id] = job

        def work() -> None:
            try:
                result = _audit_one(url, tools)
                job.update(state="done", result=result)
            except Exception as exc:  # noqa: BLE001 - reported to the page
                job.update(state="failed", error=f"{type(exc).__name__}: {exc}")

        threading.Thread(target=work, daemon=True).start()
        return {"job_id": job_id}

    def get(self, job_id: str) -> dict:
        """Return a job's state, and its result when it is done."""
        job = self.jobs.get(job_id)
        if job is None:
            raise ValueError("That audit isn't here any more. Run it again.")
        return dict(job)


jobs = AuditJobs()


def page_config(person: shared_access.Person | None = None) -> dict:
    """What the page needs to know about this computer's setup."""
    from auditors.asqatasun_runner import configured

    out: dict = {"asqatasun": configured(), "shared": person is not None}
    if person is not None:
        out.update(user=person.login, wave=person.wave)
    return out


def with_wave_credits(report: dict) -> dict:
    """Add the WAVE balance saved from the last WAVE request, when the run used WAVE."""
    if "wave" in (report.get("tools") or []):
        state = wave_credits.load()
        if state and state.get("credits_remaining") is not None:
            report["wave_credits_remaining"] = state["credits_remaining"]
    return report


def reveal_folder(folder) -> dict:  # noqa: ANN001
    """Open a results folder (or a file in it) with Finder, File Explorer or the Linux desktop."""
    import os
    import subprocess

    if sys.platform == "darwin":
        subprocess.Popen(["open", str(folder)])
    elif os.name == "nt":
        os.startfile(str(folder))  # noqa: S606 - our own runs folder
    else:
        subprocess.Popen(["xdg-open", str(folder)])
    return {"opened": str(folder)}


def make_site_report(run_id: str, payload: dict,
                     person: shared_access.Person | None = None) -> dict:
    """Write a site audit's PDF report and, when asked, open it (never on a shared agent)."""
    from site_report import write_site_report

    run = workspace(person)[0].get(run_id)
    if run.thread and run.thread.is_alive():
        raise RuntimeError("This site audit is still running. Make the report when it ends.")
    path = write_site_report(run, lang=str(payload.get("lang") or "en"),
                             client_name=str(payload.get("client_name") or "")[:200],
                             client_logo=payload.get("client_logo") or None)
    if person is not None:
        return {"file": path.name}
    if payload.get("open"):
        reveal_folder(path)
    return {"path": str(path)}


def check_one_pdf(payload: dict, person: shared_access.Person | None = None) -> dict:
    """Check one PDF by its web address. Local files aren't accepted from the browser page."""
    from auditors.pdf_runner import check_pdf

    url = validate_url(str(payload.get("url") or ""))
    check_shared_request(person, [url], [])
    return check_pdf(url)


def start_batch(payload: dict, person: shared_access.Person | None = None) -> dict:
    """Start a site audit from a sitemap or a URL list."""
    lang = "fr" if payload.get("lang") == "fr" else "en"
    urls = list(payload.get("urls") or [])
    tools = validate_tools(payload.get("tools") or ["axe"])
    if payload.get("sitemap_url"):
        check_shared_request(person, [validate_url(payload["sitemap_url"])], tools)
        urls += expand_sitemap(payload["sitemap_url"])
        if not urls:
            raise ValueError("Aucune page trouvée dans ce plan du site. Vérifiez l'adresse."
                             if lang == "fr" else "No pages were found in that sitemap. Check the address.")
    check_shared_request(person, urls, tools)
    sampled = int(payload.get("sampled_per_template", 1))
    delay = float(payload.get("delay_seconds", 2.0))
    check_pdfs = payload.get("check_pdfs", True) is not False
    result = workspace(person)[0].create(urls, tools, delay, sampled, check_pdfs)
    if person is not None and not person.wave:
        return without_paths(result, person)
    warning = wave_credits.budget_warning(result.get("planned_requests", {}).get("wave", 0), lang)
    if warning:
        result["wave_credit_warning"] = warning
    return without_paths(result, person)


class AuditHandler(BaseHTTPRequestHandler):
    person: shared_access.Person | None = None

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send_cors(200)
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        path = urlsplit(self.path)
        if path.path == "/health":
            if shared or self._origin_ok():
                self._respond(200, {"status": "ok", "shared": shared})
            return
        if not self._origin_ok():
            return
        manager, jobs = workspace(self.person)
        if path.path in ("/", "/a11yagent.html"):
            self._send_page()
            return
        font = re.match(r"^/fonts/([a-z0-9-]+\.woff2)$", path.path)
        if font and (PAGE.parent / "fonts" / font[1]).is_file():
            body = (PAGE.parent / "fonts" / font[1]).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "font/woff2")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=86400")
            self.end_headers()
            self.wfile.write(body)
            return
        if path.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if path.path == "/config":
            self._run_action(lambda: page_config(self.person))
            return
        job_match = _JOB_PATH.match(path.path)
        if job_match:
            self._run_action(lambda: jobs.get(job_match[1]))
            return
        if path.path == "/batches":
            self._run_action(lambda: {"runs": self._saved_runs()})
            return
        if path.path == "/credits":
            hidden = self.person is not None and not self.person.wave
            self._respond(200, (None if hidden else wave_credits.load()) or {"credits_remaining": None})
            return
        file_match = _FILE_PATH.match(path.path)
        if file_match:
            self._send_csv(file_match[1], file_match[2])
            return
        match = _RUN_PATH.match(path.path)
        if match and match[2] == "/site-report.pdf":
            self._send_site_report(match[1], parse_qs(path.query).get("lang", ["en"])[0])
            return
        if match and match[2] in (None, "/report"):
            top = parse_qs(path.query).get("top", ["20"])[0]
            self._run_action(lambda: without_paths(
                with_wave_credits(manager.get(match[1]).report(int(top)))
                if match[2] else manager.get(match[1]).status(), self.person))
            return
        self._respond(404, {"error": "Not found."})

    def do_POST(self) -> None:  # noqa: N802
        if not self._origin_ok():
            return
        manager, jobs = workspace(self.person)
        path = urlsplit(self.path).path
        match = _RUN_PATH.match(path)
        if match and match[2] == "/stop":
            self._run_action(lambda: without_paths(manager.stop(match[1]), self.person))
            return
        if match and match[2] == "/reveal" and self.person is None:
            self._run_action(lambda: reveal_folder(manager.get(match[1]).dir))
            return
        if match and match[2] == "/site-report":
            payload = self._read_json(MAX_REPORT_BODY_BYTES)
            if payload is not None:
                self._run_action(lambda: make_site_report(match[1], payload, self.person))
            return
        if path == "/pdf/upload":
            self._upload_pdf()
            return
        if path not in ("/audit", "/batch", "/pdf"):
            self._respond(404, {"error": "Not found. Use POST /audit, /batch or /pdf"})
            return
        payload = self._read_json()
        if payload is None:
            return
        if path == "/batch":
            self._run_action(lambda: start_batch(payload, self.person))
            return
        if path == "/pdf":
            self._run_action(lambda: check_one_pdf(payload, self.person))
            return
        url = payload.get("url")
        if not url:
            self._respond(400, {"error": "Missing required field: url"})
            return
        # On a shared agent every audit is a job, so the limit per person always applies.
        run = jobs.start if payload.get("background") or self.person else _audit_one

        def audit() -> dict:
            target = validate_url(url)
            tools = validate_tools(payload.get("tools") or ["axe"])
            check_shared_request(self.person, [target], tools)
            return run(target, tools)

        self._run_action(audit)

    def _saved_runs(self) -> list[dict]:
        """The newest site audits, newest first."""
        runs = workspace(self.person)[0].list(newest=MAX_LISTED_RUNS)
        return [without_paths(r, self.person) for r in runs]

    def _send_site_report(self, run_id: str, lang: str) -> None:
        from site_report import REPORT_NAMES

        try:
            run = workspace(self.person)[0].get(run_id)
        except ValueError as exc:
            self._respond(404, {"error": str(exc)})
            return
        path = run.dir / REPORT_NAMES["fr" if lang == "fr" else "en"]
        if not path.exists():
            self._respond(404, {"error": "Make the report first."})
            return
        self._send_file(path.read_bytes(), "application/pdf",
                        f"{run_id.rsplit('-', 2)[0]}-{path.name}")

    def _send_csv(self, run_id: str, name: str) -> None:
        try:
            run = workspace(self.person)[0].get(run_id)
        except ValueError as exc:
            self._respond(404, {"error": str(exc)})
            return
        path = run.dir / f"{name}.csv"
        if not path.exists():
            self._respond(404, {"error": f"{name}.csv isn't there yet."})
            return
        self._send_file(path.read_bytes(), "text/csv; charset=utf-8",
                        f"{run_id.rsplit('-', 2)[0]}-{name}.csv")

    def _send_file(self, body: bytes, content_type: str, name: str) -> None:
        self._send_cors(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_page(self) -> None:
        body = PAGE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _upload_pdf(self) -> None:
        from auditors.pdf_runner import check_pdf_bytes

        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            self._respond(400, {"error": "No file was sent."})
            return
        if length > MAX_PDF_UPLOAD_BYTES:
            self._respond(413, {"error": "That PDF is larger than 100 MB; check it by hand."})
            return
        data = self.rfile.read(length)
        name = unquote(self.headers.get("X-File-Name", "") or "document.pdf")
        self._run_action(lambda: check_pdf_bytes(data, name))

    def _origin_ok(self) -> bool:
        """Check who is asking. On a shared agent this also sets self.person."""
        if shared:
            try:
                self.person = shared_access.identify(self.headers)
                return True
            except shared_access.AccessDenied as exc:
                self._deny(str(exc))
                return False
        if origin_allowed(self.headers.get("Origin")):
            return True
        self._respond(403, {"error": "Requests from this website are not allowed."})
        return False

    def _deny(self, reason: str) -> None:
        if self.command != "GET" or urlsplit(self.path).path != "/":
            self._respond(403, {"error": reason})
            return
        body = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width"><title>No access: A11y Agent'
                '</title></head><body style="font:1.1rem/1.5 system-ui;margin:3rem auto;'
                'max-width:36rem;padding:0 1rem"><main><h1>You can\'t open A11y Agent yet</h1>'
                f'<p>{html.escape(reason)}</p></main></body></html>').encode()
        self.send_response(403)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self, limit: int = MAX_BODY_BYTES) -> dict | None:
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length > limit:
            self._respond(413, {"error": "Request is too large."})
            return None
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (json.JSONDecodeError, ValueError):
            self._respond(400, {"error": "Invalid JSON body"})
            return None
        if not isinstance(payload, dict):
            self._respond(400, {"error": "Send a JSON object."})
            return None
        return payload

    def _run_action(self, action) -> None:  # noqa: ANN001
        try:
            self._respond(200, action())
        except RuntimeError as exc:  # another run is still going
            self._respond(409, {"error": str(exc)})
        except (ValueError, TypeError) as exc:
            self._respond(400, {"error": str(exc)})
        except Exception as exc:  # noqa: BLE001
            self._respond(500, {"error": f"{type(exc).__name__}: {exc}"})

    def _send_cors(self, code: int) -> None:
        self.send_response(code)
        origin = self.headers.get("Origin")
        if origin and not shared and origin_allowed(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-File-Name")

    def _respond(self, code: int, data: dict | list) -> None:
        body = json.dumps(data).encode()
        self._send_cors(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args) -> None:  # noqa: ANN002
        print(f"[audit] {self.address_string()} - {fmt % args}", flush=True)


if __name__ == "__main__":
    if "--shared" in sys.argv:
        if not shared_access.allowed_logins():
            sys.exit("Shared mode needs a list of people. Add A11Y_SHARED_USERS to "
                     "a11y_agent.env; see .env.example.")
        shared = True
        netguard.turn_on()
    server = ThreadingHTTPServer((HOST, PORT), AuditHandler)
    if "--open" in sys.argv:  # the server is listening now, so the page can load
        import webbrowser

        webbrowser.open(f"http://{HOST}:{PORT}/")
    print(f"Audit server listening on http://{HOST}:{PORT}")
    print(f"Open http://{HOST}:{PORT}/ in your browser. Ctrl-C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        sys.exit(0)
