#!/usr/bin/env python3
"""Throttled, resumable multi-page audits with CSV reports for spreadsheets."""

from __future__ import annotations

import base64
import csv
import inspect
import json
import os
import re
import ssl
import threading
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import netguard

try:
    import certifi

    _SSL_CTX: ssl.SSLContext | None = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    _SSL_CTX = None

VALID_TOOLS = ("axe", "wave", "lighthouse", "asqatasun")
# paid or slow, so run per template by default
SAMPLED_TOOLS = ("wave", "lighthouse", "asqatasun")
MIN_DELAY_SECONDS = 0.5
MAX_URLS = 5000
MAX_PDFS = 50  # PDFs checked per run
MAX_CHILD_SITEMAPS = 50
MAX_EASY_CHECK_PAGES = 5  # pages (one per page type) that get the W3C Easy Checks
EVIDENCE_DIR = "evidence"  # screenshots for the site report, inside the run folder
MAX_SITEMAP_BYTES = 20_000_000
RETRY_WAIT_SECONDS = 60.0
MAX_CONSECUTIVE_BLOCKS = 5
BLOCK_STATUSES = {403, 429, 503}
_RUN_ID = re.compile(r"^[a-z0-9][a-z0-9.-]{0,120}$")

PAGE_COLUMNS = [
    "url", "template", "status", "final_url", "title", "lang", "h1_count",
    "images_missing_alt", "noindex", "links_to_accessibility_statement",
    "axe_violations", "axe_critical", "axe_serious", "axe_moderate", "axe_minor",
    "axe_needs_review", "axe_rules", "wave_errors", "wave_contrast", "wave_alerts", "wave_aim",
    "lighthouse_accessibility", "asqatasun_mark", "asqatasun_failed", "asqatasun_audit_id",
    "tools_run", "error",
]
DOCUMENT_COLUMNS = [
    "pdf_url", "file_name", "found_on", "result", "failed_rules", "failed_checks", "wcag",
    "top_rules", "error",
]
ISSUE_COLUMNS = [
    "tool", "rule", "severity", "wcag", "pages_affected", "templates", "instances",
    "description", "help_url", "sample_urls", "screenshot_required", "screenshot",
]
REQUIRED_ANSWERS = ("yes", "no")


def runs_root() -> Path:
    """Return the directory that stores batch runs."""
    return Path(os.environ.get("A11Y_AGENT_RUNS", Path.home() / ".a11y_agent" / "runs"))


def default_runners() -> dict[str, Callable[[str], dict[str, Any]]]:
    """Import the auditors lazily so unused tools add no startup cost."""
    from auditors.axe_runner import run_axe
    from auditors.lighthouse_runner import run_lighthouse
    from auditors.asqatasun_runner import run_asqatasun
    from auditors.wave_runner import run_wave

    return {"axe": run_axe, "wave": run_wave, "lighthouse": run_lighthouse,
            "asqatasun": run_asqatasun}


def default_pdf_checker() -> Callable[[str], dict[str, Any]]:
    """Import the veraPDF runner lazily."""
    from auditors.pdf_runner import check_pdf

    return check_pdf


def is_pdf_url(url: str) -> bool:
    """True when a URL's path ends in .pdf."""
    return urllib.parse.urlsplit(url).path.lower().endswith(".pdf")


def validate_url(url: str) -> str:
    """Return a stripped http(s) URL, or raise ValueError with a fix."""
    url = url.strip()
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError(f"Not a full http(s) URL: {url!r}. Include https://.")
    return url


def validate_tools(tools: list[str]) -> list[str]:
    """Return tools with duplicates removed, or raise ValueError for unknown names."""
    unknown = [t for t in tools if t not in VALID_TOOLS]
    if unknown or not tools:
        raise ValueError(f"Choose tools from {list(VALID_TOOLS)}. Received: {tools}.")
    return list(dict.fromkeys(tools))


def template_for(url: str) -> str:
    """Guess a page's template from its path, such as products or blogs/article."""
    parts = [p for p in urllib.parse.urlsplit(url).path.split("/") if p]
    if not parts:
        return "home"
    if len(parts) >= 3 and parts[0] == "collections" and parts[2] == "products":
        return "products"
    if parts[0] == "blogs":
        return "blogs/article" if len(parts) >= 3 else "blogs/landing"
    return parts[0] if len(parts) > 1 else "root-page"


def easy_check_pages(urls: list[str], limit: int = MAX_EASY_CHECK_PAGES) -> list[str]:
    """The first page of each page type, up to limit: where the Easy Checks run."""
    chosen: dict[str, str] = {}
    for url in urls:
        if len(chosen) >= limit:
            break
        chosen.setdefault(template_for(url), url)
    return list(chosen.values())


def _accepts(runner: Callable[..., Any], name: str) -> bool:
    """True when a runner takes a keyword argument (test doubles often take only the URL)."""
    try:
        params = inspect.signature(runner).parameters
    except (TypeError, ValueError):
        return False
    return name in params or any(p.kind is p.VAR_KEYWORD for p in params.values())


def _safe_name(text: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", text.lower()).strip("-")[:60] or "item"


def _fetch_text(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "A11y-Agent/1.0"})
    with netguard.open_url(request, timeout=30, context=_SSL_CTX) as response:
        return response.read(MAX_SITEMAP_BYTES).decode("utf-8", "replace")


def _unescape(text: str) -> str:
    return (
        text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        .replace("&apos;", "'").replace("&quot;", '"')
    )


def expand_sitemap(url: str, fetch: Callable[[str], str] = _fetch_text) -> list[str]:
    """Return page URLs from a sitemap or index, following same-host child sitemaps.

    Locations are matched as text rather than parsed as XML, so a hostile sitemap
    can't trigger entity expansion.
    """
    host = urllib.parse.urlsplit(validate_url(url)).netloc
    pages: list[str] = []
    queue, seen = [url], set()
    while queue and len(seen) < MAX_CHILD_SITEMAPS and len(pages) < MAX_URLS:
        current = queue.pop(0)
        if current in seen:
            continue
        seen.add(current)
        body = fetch(current)
        for block, kind in ((body, "sitemap"), (body, "url")):
            pattern = rf"<{kind}\b[^>]*>(.*?)</{kind}>"
            for entry in re.findall(pattern, block, re.S | re.I):
                found = re.search(r"<loc>\s*(.*?)\s*</loc>", entry, re.S | re.I)
                if not found:
                    continue
                loc = _unescape(found[1])
                if urllib.parse.urlsplit(loc).netloc != host:
                    continue
                (queue if kind == "sitemap" else pages).append(loc)
    return list(dict.fromkeys(pages))[:MAX_URLS]


def plan_tools(
    urls: list[str], tools: list[str], per_template: int
) -> dict[str, list[str]]:
    """Assign tools per URL. Sampled tools run on the first N per template; 0 means all."""
    used: dict[str, int] = defaultdict(int)
    plan: dict[str, list[str]] = {}
    for url in urls:
        template = template_for(url)
        chosen = [t for t in tools if t not in SAMPLED_TOOLS]
        if per_template == 0 or used[template] < per_template:
            chosen += [t for t in tools if t in SAMPLED_TOOLS]
            used[template] += 1
        plan[url] = chosen
    return plan


def _safe_cell(value: Any) -> Any:
    """Stop page-supplied text from running as a formula when opened in a spreadsheet."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def _impact_counts(violations: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for violation in violations:
        counts[violation.get("impact") or "unknown"] += 1
    return counts


def _wave_count(wave: dict[str, Any], category: str) -> Any:
    return wave.get("categories", {}).get(category, {}).get("count", "")


def _wave_aim(wave: dict[str, Any]) -> float | None:
    """WAVE's AIM score for the page: 1 to 10 against the WebAIM Million, 5 about average."""
    score = (wave.get("statistics") or {}).get("AIMscore")
    return float(score) if isinstance(score, (int, float)) else None


def aim_summary(records: list[dict[str, Any]], lowest: int = 5) -> dict[str, Any] | None:
    """Average WAVE AIM score across the pages WAVE checked, and the lowest-scoring pages."""
    scores = [(s, r["url"]) for r in records
              if (s := _wave_aim(r.get("wave") or {})) is not None]
    if not scores:
        return None
    ranked = sorted(scores)
    return {
        "average": round(sum(s for s, _ in scores) / len(scores), 1),
        "lowest_score": ranked[0][0], "highest_score": ranked[-1][0], "pages": len(scores),
        "lowest_pages": [{"url": u, "aim": s} for s, u in ranked[:max(0, lowest)]],
        "about": ("WAVE's Accessibility IMpact (AIM) score, 1 to 10, compared with the WebAIM "
                  "Million home pages; 5 is about average. It is the automated part of WebAIM's "
                  "AIM only, not a conformance rating."),
    }


def page_row(record: dict[str, Any]) -> dict[str, Any]:
    """Flatten one stored page result into a pages.csv row."""
    axe = record.get("axe") or {}
    wave = record.get("wave") or {}
    lighthouse = record.get("lighthouse") or {}
    asqa = record.get("asqatasun") or {}
    page = axe.get("page") or {}
    violations = axe.get("violations") or []
    impact = _impact_counts(violations)
    errors = [f"{t}: {record[t]['error']}" for t in VALID_TOOLS
              if isinstance(record.get(t), dict) and record[t].get("error")]
    return {
        "url": record["url"],
        "template": template_for(record["url"]),
        "status": page.get("status", ""),
        "final_url": page.get("final_url", ""),
        "title": page.get("title", ""),
        "lang": page.get("lang", ""),
        "h1_count": page.get("h1_count", ""),
        "images_missing_alt": page.get("images_missing_alt", ""),
        "noindex": page.get("noindex", ""),
        "links_to_accessibility_statement": page.get("has_accessibility_link", ""),
        "axe_violations": axe.get("violation_count", ""),
        "axe_critical": impact.get("critical", 0) if violations else "",
        "axe_serious": impact.get("serious", 0) if violations else "",
        "axe_moderate": impact.get("moderate", 0) if violations else "",
        "axe_minor": impact.get("minor", 0) if violations else "",
        "axe_needs_review": axe.get("incomplete", ""),
        "axe_rules": "; ".join(v["id"] for v in violations),
        "wave_errors": _wave_count(wave, "error"),
        "wave_contrast": _wave_count(wave, "contrast"),
        "wave_alerts": _wave_count(wave, "alert"),
        "wave_aim": _wave_aim(wave) if _wave_aim(wave) is not None else "",
        "lighthouse_accessibility": (lighthouse.get("scores") or {}).get("accessibility", ""),
        "asqatasun_mark": asqa.get("mark", "") if asqa.get("mark") is not None else "",
        "asqatasun_failed": (asqa.get("counts") or {}).get("failed", ""),
        "asqatasun_audit_id": asqa.get("audit_id", ""),
        "tools_run": "; ".join(t for t in VALID_TOOLS if t in record),
        "error": " | ".join(errors),
    }


def pdf_targets(cfg: dict[str, Any], records: list[dict[str, Any]]) -> dict[str, str]:
    """Return PDFs to check, mapped to the first page that links to them (or 'sitemap')."""
    found: dict[str, str] = {u: "sitemap" for u in cfg.get("pdf_urls") or []}
    for record in records:
        page = (record.get("axe") or {}).get("page") or {}
        for link in page.get("pdf_links") or []:
            found.setdefault(link.split("#")[0], record["url"])
    return dict(list(found.items())[:MAX_PDFS])


def document_row(doc: dict[str, Any]) -> dict[str, Any]:
    """Flatten one PDF result into a documents.csv row."""
    rules = doc.get("failed_rules") or []
    if doc.get("error"):
        result = "not checked"
    else:
        result = "passed automated checks" if doc.get("compliant") else "failed"
    wcag = sorted({c.strip() for r in rules for c in (r.get("wcag") or "").split(";") if c.strip()})
    return {
        "pdf_url": doc.get("source", ""), "file_name": doc.get("file_name", ""),
        "found_on": doc.get("found_on", ""), "result": result,
        "failed_rules": doc.get("failed_rule_count", "") if not doc.get("error") else "",
        "failed_checks": doc.get("failed_checks", "") if not doc.get("error") else "",
        "wcag": "; ".join(wcag),
        "top_rules": "; ".join(f"{r['rule']} {r['description']}" for r in rules[:5]),
        "error": (doc.get("error") or "").splitlines()[0] if doc.get("error") else "",
    }


def documents_summary(docs: list[dict[str, Any]], top: int = 20) -> dict[str, Any]:
    """Summarize PDF results: counts and the rules that fail in the most documents."""
    rules: dict[str, dict[str, Any]] = {}
    for doc in docs:
        for rule in doc.get("failed_rules") or []:
            item = rules.setdefault(rule["rule"], {
                "rule": rule["rule"], "description": rule.get("description", ""),
                "wcag": rule.get("wcag", ""), "documents": 0, "failed_checks": 0})
            item["documents"] += 1
            item["failed_checks"] += rule.get("failed_checks", 0)
    top_rules = sorted(rules.values(), key=lambda r: (-r["documents"], -r["failed_checks"]))
    skipped = next((d["error"] for d in docs if d.get("skipped")), "")
    return {
        "checked": sum(1 for d in docs if not d.get("error")),
        "failed": sum(1 for d in docs if not d.get("error") and not d.get("compliant")),
        "passed": sum(1 for d in docs if not d.get("error") and d.get("compliant")),
        "not_checked": sum(1 for d in docs if d.get("error")),
        "skipped_reason": skipped,
        "top_rules": top_rules[:max(0, top)],
        "documents": [document_row(d) for d in docs],
    }


def aggregate_issues(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group findings by rule so a template bug is one row, worst and widest first."""
    issues: dict[tuple[str, str], dict[str, Any]] = {}

    def add(tool: str, rule: str, severity: str, wcag: str, nodes: int, text: str,
            help_url: str, url: str) -> None:
        item = issues.setdefault((tool, rule), {
            "tool": tool, "rule": rule, "severity": severity, "wcag": wcag, "urls": [],
            "templates": set(), "instances": 0, "description": text, "help_url": help_url,
        })
        item["urls"].append(url)
        item["templates"].add(template_for(url))
        item["instances"] += nodes

    for record in records:
        url = record["url"]
        for v in (record.get("axe") or {}).get("violations") or []:
            add("axe", v["id"], v.get("impact") or "unknown", "; ".join(v.get("wcag") or []),
                v.get("nodes", 0), v.get("description", ""), v.get("help_url", ""), url)
        categories = (record.get("wave") or {}).get("categories") or {}
        for category in ("error", "contrast"):
            for rule, item in (categories.get(category, {}).get("items") or {}).items():
                add("wave", rule, category, "", item.get("count", 0),
                    item.get("description", ""), "", url)
        lighthouse = (record.get("lighthouse") or {}).get("accessibility_failures") or []
        for failure in lighthouse:
            add("lighthouse", failure["id"], "failed", "", 1, failure.get("title", ""), "", url)
        for test in (record.get("asqatasun") or {}).get("failed_tests") or []:
            rule = test.get("test") or test.get("criterion") or "unknown"
            add("asqatasun", rule, "failed", "; ".join(test.get("wcag") or []), 1,
                test.get("title") or test.get("theme", ""), test.get("help_url", ""), url)

    order = {"critical": 0, "serious": 1, "error": 1, "contrast": 2, "failed": 2, "moderate": 3,
             "minor": 4}
    rows = [{
        **{k: v[k] for k in ("tool", "rule", "severity", "wcag", "instances", "description",
                             "help_url")},
        "pages_affected": len(v["urls"]),
        "templates": "; ".join(sorted(v["templates"])),
        "sample_urls": "; ".join(v["urls"][:5]),
    } for v in issues.values()]
    rows.sort(key=lambda r: (order.get(r["severity"], 5), -r["pages_affected"], r["rule"]))
    return rows


class BatchRun:
    """One audit run stored on disk, so it can be stopped and resumed."""

    def __init__(self, run_id: str, root: Path | None = None) -> None:
        """Bind to a run directory after checking the ID can't escape the runs folder."""
        if not _RUN_ID.match(run_id):
            raise ValueError(f"Invalid run ID: {run_id!r}.")
        self.run_id = run_id
        self.dir = (root or runs_root()) / run_id
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None
        self.state = "idle"
        self.detail = ""

    @property
    def results_path(self) -> Path:
        """Path of the append-only results log."""
        return self.dir / "results.jsonl"

    @property
    def pdfs_path(self) -> Path:
        """Path of the append-only PDF results log."""
        return self.dir / "pdfs.jsonl"

    def config(self) -> dict[str, Any]:
        """Read the saved run settings."""
        return json.loads((self.dir / "config.json").read_text(encoding="utf-8"))

    def records(self) -> list[dict[str, Any]]:
        """Read saved page results, skipping a partial last line after a crash."""
        return self._read_log(self.results_path)

    def pdf_records(self) -> list[dict[str, Any]]:
        """Read saved PDF results."""
        return self._read_log(self.pdfs_path)

    @staticmethod
    def _read_log(path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        out = []
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return out

    def export(self) -> dict[str, str]:
        """Write pages.csv and issues.csv and return their paths."""
        records = self.records()
        files = {"pages": self.dir / "pages.csv", "issues": self.dir / "issues.csv"}
        required = self.screenshot_required()  # keep what people typed in the last copy
        issues = aggregate_issues(records)
        for issue in issues:
            shot = self.evidence_dir / f"rule-{_safe_name(issue['rule'])}.jpg"
            issue["screenshot"] = (f"{EVIDENCE_DIR}/{shot.name}"
                                   if issue["tool"] == "axe" and shot.is_file() else "")
            issue["screenshot_required"] = required.get((issue["tool"], issue["rule"]), "no")
        rows = {"pages": [page_row(r) for r in records], "issues": issues}
        columns = {"pages": PAGE_COLUMNS, "issues": ISSUE_COLUMNS}
        docs = self.pdf_records()
        if docs:
            files["documents"] = self.dir / "documents.csv"
            rows["documents"] = [document_row(d) for d in docs]
            columns["documents"] = DOCUMENT_COLUMNS
        for key, path in files.items():
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.DictWriter(handle, fieldnames=columns[key])
                writer.writeheader()
                for row in rows[key]:
                    writer.writerow({k: _safe_cell(v) for k, v in row.items()})
        return {k: str(v) for k, v in files.items()}

    def screenshot_required(self) -> dict[tuple[str, str], str]:
        """The screenshot_required answers in issues.csv, keyed by (tool, rule).

        People set them in a spreadsheet, so anything starting with y counts as "yes" and
        anything else as "no". A missing file or column gives an empty answer set.
        """
        path = self.dir / "issues.csv"
        answers: dict[tuple[str, str], str] = {}
        try:
            with open(path, newline="", encoding="utf-8-sig") as handle:
                for row in csv.DictReader(handle):
                    value = (row.get("screenshot_required") or "").strip().lower()
                    tool = (row.get("tool") or "").lstrip("'")
                    rule = (row.get("rule") or "").lstrip("'")
                    if value:
                        answers[(tool, rule)] = "yes" if value.startswith("y") else "no"
        except (OSError, csv.Error):
            pass
        return answers

    @property
    def evidence_dir(self) -> Path:
        """Screenshots kept for the site report."""
        return self.dir / EVIDENCE_DIR

    def _shot_rules(self) -> set[str]:
        """Rules that already have a screenshot, so later pages skip them."""
        if not self.evidence_dir.is_dir():
            return set()
        return {p.stem[len("rule-"):] for p in self.evidence_dir.glob("rule-*.jpg")}

    def _save_image(self, data_url: str, name: str) -> str | None:
        """Write a data-URL JPEG into the evidence folder; return its path in the run folder."""
        if not isinstance(data_url, str) or not data_url.startswith("data:image/jpeg;base64,"):
            return None
        self.evidence_dir.mkdir(exist_ok=True)
        path = self.evidence_dir / name
        path.write_bytes(base64.b64decode(data_url.split(",", 1)[1]))
        return f"{EVIDENCE_DIR}/{name}"

    def _store_evidence(self, record: dict[str, Any]) -> None:
        """Move screenshots out of the record into files, so results.jsonl stays small."""
        axe = record.get("axe") or {}
        for v in axe.get("violations") or []:
            shot = v.pop("screenshot", None)
            if shot:
                saved = self._save_image(shot, f"rule-{_safe_name(v.get('id', ''))}.jpg")
                if saved:
                    v["screenshot_file"] = saved
        checks = axe.get("easy_checks") or []
        slug = _safe_name(template_for(record["url"]))
        for check in checks:
            shot = check.pop("screenshot", None)
            if shot:
                saved = self._save_image(shot, f"easy-{slug}-{_safe_name(check.get('id', ''))}.jpg")
                if saved:
                    check["screenshot_file"] = saved

    def _audit(self, url: str, tools: list[str],
               runners: dict[str, Callable[[str], dict[str, Any]]],
               evidence: bool = False, easy: bool = False) -> dict[str, Any]:
        record: dict[str, Any] = {"url": url}
        for tool in tools:
            try:
                runner = runners[tool]
                if tool == "axe" and evidence and _accepts(runner, "skip_screenshots"):
                    record[tool] = runner(url, screenshots=True, easy_checks=easy,
                                          skip_screenshots=self._shot_rules())
                else:
                    record[tool] = runner(url)
            except Exception as exc:  # noqa: BLE001 - one bad page must not end the run
                record[tool] = {"error": f"{type(exc).__name__}: {exc}"}
        if evidence:
            self._store_evidence(record)
        return record

    @staticmethod
    def _blocked(record: dict[str, Any]) -> bool:
        return ((record.get("axe") or {}).get("page") or {}).get("status") in BLOCK_STATUSES

    def _check_pdfs(self, cfg: dict[str, Any],
                    checker: Callable[[str], dict[str, Any]]) -> bool:
        """Check PDFs found on the pages. Returns False if stopped part way."""
        done = {d.get("source") for d in self.pdf_records()}
        targets = pdf_targets(cfg, self.records())
        for pdf_url, found_on in targets.items():
            if pdf_url in done:
                continue
            if self.stop_event.is_set():
                return False
            self.detail = f"Checking PDFs ({len(done) + 1} of {len(targets)})."
            try:
                doc = checker(pdf_url)
            except Exception as exc:  # noqa: BLE001 - one bad PDF must not end the run
                doc = {"source": pdf_url, "error": f"{type(exc).__name__}: {exc}"}
            doc = {**doc, "source": pdf_url, "found_on": found_on}
            with open(self.pdfs_path, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(doc) + "\n")
            done.add(pdf_url)
            if doc.get("skipped"):  # veraPDF isn't installed: one note is enough
                return True
            self.stop_event.wait(cfg["delay_seconds"])
        return True

    def _work(self, runners: dict[str, Callable[[str], dict[str, Any]]],
              retry_wait: float) -> None:
        cfg = self.config()
        done = {r["url"] for r in self.records()}
        plan = plan_tools(cfg["urls"], cfg["tools"], cfg["sampled_per_template"])
        evidence = bool(cfg.get("evidence")) and "axe" in cfg["tools"]
        easy_pages = set(easy_check_pages(cfg["urls"])) if evidence else set()
        blocks = 0
        self.state = "running"
        try:
            for url in cfg["urls"]:
                if self.stop_event.is_set():
                    self.state, self.detail = "stopped", "Stopped on request."
                    return
                if url in done:
                    continue
                options = {"evidence": evidence, "easy": url in easy_pages}
                record = self._audit(url, plan[url], runners, **options)
                if self._blocked(record) and not self.stop_event.wait(retry_wait):
                    record = self._audit(url, plan[url], runners, **options)
                if self._blocked(record):
                    blocks += 1
                    if blocks >= MAX_CONSECUTIVE_BLOCKS:
                        self.state = "paused"
                        self.detail = (f"Paused after {blocks} blocked pages in a row. "
                                       "The site may be rate limiting. Resume later, with a "
                                       "longer delay.")
                        return
                    continue  # left unsaved so a resume tries this page again
                blocks = 0
                with open(self.results_path, "a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record) + "\n")
                self.stop_event.wait(cfg["delay_seconds"])
            if cfg.get("check_pdfs"):
                checker = runners.get("pdf") or default_pdf_checker()
                if not self._check_pdfs(cfg, checker):
                    self.state, self.detail = "stopped", "Stopped on request."
                    return
            self.state, self.detail = "finished", ""
        except Exception as exc:  # noqa: BLE001 - surfaced through status
            self.state, self.detail = "failed", f"{type(exc).__name__}: {exc}"
        finally:
            self.export()

    def start(self, runners: dict[str, Callable[[str], dict[str, Any]]] | None = None,
              retry_wait: float = RETRY_WAIT_SECONDS,
              on_done: Callable[[], None] | None = None) -> None:
        """Run or resume the audit on a background thread; call on_done when it ends."""
        self.stop_event.clear()
        self.state, self.detail = "running", ""

        def work() -> None:
            try:
                self._work(runners or default_runners(), retry_wait)
            finally:
                if on_done:
                    on_done()

        self.thread = threading.Thread(target=work, daemon=True)
        self.thread.start()

    def status(self) -> dict[str, Any]:
        """Summarize progress. A run with no live thread is reported as interrupted."""
        cfg = self.config()
        alive = bool(self.thread and self.thread.is_alive())
        records = self.records()
        done = len({r["url"] for r in records})
        state = self.state
        docs = self.pdf_records()
        pdfs_done = len({d.get("source") for d in docs})
        pdfs_found = len(pdf_targets(cfg, records)) if cfg.get("check_pdfs") else 0
        pdfs_pending = pdfs_done < pdfs_found and not any(d.get("skipped") for d in docs)
        if state in ("idle", "running") and not alive:
            complete = done >= len(cfg["urls"]) and not pdfs_pending
            state = "finished" if complete else "interrupted"
        out = {
            "run_id": self.run_id, "state": state, "detail": self.detail,
            "pages_done": done, "pages_total": len(cfg["urls"]), "tools": cfg["tools"],
            "output_folder": str(self.dir),
        }
        if cfg.get("check_pdfs"):
            out.update(check_pdfs=True, pdfs_found=pdfs_found, pdfs_done=pdfs_done)
        if state == "queued":
            out["message"] = (f"Queued: {self.detail} You can stop it to take it out of "
                              "the queue.")
        return out

    def report(self, top: int = 20) -> dict[str, Any]:
        """Export the CSVs and return a summary with the leading issues."""
        files = self.export()
        records = self.records()
        issues = aggregate_issues(records)
        by_template: dict[str, dict[str, int]] = defaultdict(
            lambda: {"pages": 0, "pages_with_axe_violations": 0, "pages_with_errors": 0})
        for row in map(page_row, records):
            item = by_template[row["template"]]
            item["pages"] += 1
            item["pages_with_axe_violations"] += 1 if row["axe_violations"] else 0
            item["pages_with_errors"] += 1 if row["error"] else 0
        docs = self.pdf_records()
        aim = aim_summary(records)
        return {
            **self.status(), "files": files, "templates": dict(by_template),
            **({"wave_aim": aim} if aim else {}),
            "unique_issues": len(issues), "top_issues": issues[:max(0, top)],
            **({"documents": documents_summary(docs, top)} if docs else {}),
            "note": ("Automated tools catch only part of WCAG. Clean results do not show "
                     "conformance, and interactive states were not exercised."),
        }


class BatchManager:
    """Create and track runs. One runs at a time, to stay gentle on sites and on the
    computer; runs started while another is going wait in a queue and start in order."""

    def __init__(self, runners: dict[str, Callable[[str], dict[str, Any]]] | None = None,
                 retry_wait: float = RETRY_WAIT_SECONDS, root: Path | None = None) -> None:
        """Store optional runner overrides for tests, and a runs folder other than the default."""
        self.root = root
        self.runners = runners
        self.retry_wait = retry_wait
        self.runs: dict[str, BatchRun] = {}
        self.queue: list[str] = []
        self.lock = threading.Lock()

    def get(self, run_id: str) -> BatchRun:
        """Return a known run, loading it from disk if this process didn't start it."""
        run = self.runs.get(run_id) or BatchRun(run_id, self.root)
        if not (run.dir / "config.json").exists():
            raise ValueError(f"No audit run named {run_id!r}. Use list_batch_audits to see runs.")
        self.runs[run_id] = run
        return run

    def _active(self) -> BatchRun | None:
        """The run that is going now, if any."""
        for run in self.runs.values():
            if run.thread and run.thread.is_alive():
                return run
        return None

    def _launch_or_queue(self, run: BatchRun) -> None:
        """Start the run now, or queue it behind the active one. Call with self.lock held."""
        active = self._active()
        if active is None and not self.queue:
            run.start(self.runners, self.retry_wait, on_done=self._start_next)
            return
        if run.run_id not in self.queue:
            self.queue.append(run.run_id)
        run.state = "queued"
        busy = active.status() if active else None
        run.detail = (f"Waiting for {busy['run_id']} to finish ({busy['pages_done']} of "
                      f"{busy['pages_total']} pages done). It starts on its own after that."
                      if busy else "Waiting for the audits ahead of it to finish.")

    def _start_next(self) -> None:
        """Start the next queued run, if any (called when a run ends)."""
        with self.lock:
            while self.queue:
                run = self.runs.get(self.queue.pop(0))
                if run is not None and run.state == "queued":
                    run.start(self.runners, self.retry_wait, on_done=self._start_next)
                    break
            for run_id in self.queue:  # refresh the waiting messages
                self._launch_or_queue(self.runs[run_id])

    def create(self, urls: list[str], tools: list[str], delay_seconds: float,
               sampled_per_template: int, check_pdfs: bool = True,
               evidence: bool = True) -> dict[str, Any]:
        """Validate the request, save its settings and start the run.

        With check_pdfs, PDFs linked from the pages (and PDFs in the URL list) are
        checked with veraPDF after the pages. With evidence, axe photographs the first
        place each kind of problem appears, and the W3C Easy Checks run on one page of
        each page type, for the site report PDF.
        """
        tools = validate_tools(tools)
        every = list(dict.fromkeys(validate_url(u) for u in urls))
        clean = [u for u in every if not is_pdf_url(u)]
        pdf_urls = [u for u in every if is_pdf_url(u)]
        if not check_pdfs:
            pdf_urls = []
        if (not clean and not pdf_urls) or len(clean) > MAX_URLS:
            raise ValueError(f"Provide between 1 and {MAX_URLS} URLs. Received {len(clean)}.")
        if sampled_per_template < 0:
            raise ValueError("sampled_tools_per_template must be 0 (all pages) or more.")
        with self.lock:
            host = urllib.parse.urlsplit((clean or pdf_urls)[0]).hostname or "site"
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
            run = BatchRun(f"{host.lower()}-{stamp}", self.root)
            run.dir.mkdir(parents=True, exist_ok=False)
            config = {"urls": clean, "tools": tools, "sampled_per_template": sampled_per_template,
                      "delay_seconds": max(MIN_DELAY_SECONDS, delay_seconds),
                      "check_pdfs": bool(check_pdfs), "pdf_urls": pdf_urls,
                      "evidence": bool(evidence)}
            (run.dir / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
            self.runs[run.run_id] = run
            self._launch_or_queue(run)
        plan = plan_tools(clean, tools, sampled_per_template)
        return {**run.status(), "planned_requests": {
            t: sum(t in chosen for chosen in plan.values()) for t in tools}}

    def resume(self, run_id: str, delay_seconds: float | None = None) -> dict[str, Any]:
        """Continue a stopped, paused or interrupted run, skipping saved pages."""
        with self.lock:
            run = self.get(run_id)
            if run.thread and run.thread.is_alive():
                return run.status()  # already going
            if delay_seconds is not None:
                config = run.config()
                config["delay_seconds"] = max(MIN_DELAY_SECONDS, delay_seconds)
                (run.dir / "config.json").write_text(json.dumps(config, indent=2),
                                                     encoding="utf-8")
            self._launch_or_queue(run)
        return run.status()

    def stop(self, run_id: str) -> dict[str, Any]:
        """Ask a run to stop after its current page (or take it out of the queue)."""
        run = self.get(run_id)
        with self.lock:
            if run_id in self.queue:
                self.queue.remove(run_id)
                run.state, run.detail = "stopped", "Removed from the queue before it started."
                return run.status()
        run.stop_event.set()
        if run.thread:
            run.thread.join(timeout=1)
        return run.status()

    def list(self, newest: int = 0) -> list[dict[str, Any]]:
        """Return the status of every saved run by name, or of the newest few, newest first."""
        root = self.root or runs_root()
        if not root.exists():
            return []
        names = [p.name for p in sorted(root.iterdir()) if (p / "config.json").exists()]
        if newest:  # a run ID ends with its start time
            names = sorted(names, key=lambda n: n[-15:], reverse=True)[:newest]
        return [self.get(name).status() for name in names]
