#!/usr/bin/env python3
"""Check PDFs for accessibility with veraPDF (PDF/UA-1, the machine-checkable part).

veraPDF is free and open source (Java) and runs on Mac, Windows and Linux.
It checks the requirements a machine can verify; reading order, the meaning of
alt text and table structure still need a person with a screen reader.
"""

from __future__ import annotations

import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import netguard

try:
    import certifi

    _SSL_CTX: ssl.SSLContext | None = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    _SSL_CTX = None

MAX_PDF_BYTES = 100_000_000
DOWNLOAD_TIMEOUT = 60
VERAPDF_TIMEOUT = 300
MAX_RULES = 40      # failed rules kept per document
MAX_EXAMPLES = 3    # error messages kept per rule
PROFILE = "ua1"     # PDF/UA-1 (ISO 14289-1)

INSTALL_HELP = (
    "veraPDF not found, so PDFs were not checked.\n"
    "Install Java (https://adoptium.net), then veraPDF (https://verapdf.org/software/),\n"
    "and choose the Greenfield edition. Then either add the veraPDF folder to your PATH,\n"
    "or put its full path in a11y_agent.env, for example:\n"
    "  VERAPDF_PATH=/Users/you/verapdf/verapdf\n"
    "  VERAPDF_PATH=C:\\Users\\you\\verapdf\\verapdf.bat"
)

# Approximate WCAG success criteria for PDF/UA-1 clauses (after the Matterhorn Protocol).
# Treat these as pointers for the reviewer, not as conformance results.
_CLAUSE_WCAG = [
    ("7.18.5", "2.4.4; 4.1.2"),   # links
    ("7.18.4", "4.1.2"),          # form fields
    ("7.18", "1.3.1; 4.1.2"),     # annotations
    ("7.15", "4.1.2"),            # XFA forms
    ("7.21", "1.1.1"),            # fonts: text must be extractable
    ("7.10", "1.3.1"),
    ("7.9", "1.3.1"),             # notes and references
    ("7.7", "1.1.1"),             # mathematical expressions
    ("7.6", "1.3.1"),             # lists
    ("7.5", "1.3.1"),             # tables
    ("7.4", "1.3.1; 2.4.6"),      # headings
    ("7.3", "1.1.1"),             # figures
    ("7.2", "1.3.1; 1.3.2"),      # text
    ("7.1", "1.3.1; 1.3.2"),      # tagging, artifacts, structure
]
_KEYWORD_WCAG = [
    (re.compile(r"\blang|natural language", re.I), "3.1.1; 3.1.2"),
    (re.compile(r"title|DisplayDocTitle", re.I), "2.4.2"),
    (re.compile(r"\bAlt\b|alternate description|alternative", re.I), "1.1.1"),
]


def wcag_for(clause: str, description: str = "") -> str:
    """Return the WCAG criteria a PDF/UA-1 rule most likely relates to, or ''."""
    for pattern, criteria in _KEYWORD_WCAG:
        if pattern.search(description):
            return criteria
    for prefix, criteria in _CLAUSE_WCAG:
        if clause == prefix or clause.startswith(prefix + "."):
            return criteria
    return ""


def _env_file_value(key: str) -> str:
    path = Path(__file__).resolve().parent.parent / "a11y_agent.env"
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            name, _, value = line.strip().partition("=")
            if name.strip() == key and value.strip():
                return value.strip().strip('"')
    except OSError:
        pass
    return ""


def find_verapdf() -> str | None:
    """Return the full path of the veraPDF launcher, or None.

    Order: VERAPDF_PATH (environment, then a11y_agent.env), the PATH, then the
    installer's default folder (~/verapdf). On Windows the launcher is verapdf.bat.
    """
    configured = os.environ.get("VERAPDF_PATH") or _env_file_value("VERAPDF_PATH")
    if configured:
        path = Path(configured).expanduser()
        if path.is_dir():
            path = path / ("verapdf.bat" if os.name == "nt" else "verapdf")
        return str(path) if path.is_file() else None
    found = shutil.which("verapdf")
    if found:
        return found
    default = Path.home() / "verapdf" / ("verapdf.bat" if os.name == "nt" else "verapdf")
    return str(default) if default.is_file() else None


def _download(url: str, folder: str) -> str:
    """Save a PDF from url into folder and return its path. Raises ValueError on problems."""
    request = urllib.request.Request(url, headers={"User-Agent": "A11y-Agent/1.0"})
    with netguard.open_url(request, timeout=DOWNLOAD_TIMEOUT, context=_SSL_CTX) as resp:
        data = resp.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise ValueError(f"PDF is larger than {MAX_PDF_BYTES // 1_000_000} MB; check it by hand.")
    if b"%PDF" not in data[:1024]:
        raise ValueError("That address didn't return a PDF file.")
    path = os.path.join(folder, "document.pdf")
    with open(path, "wb") as handle:
        handle.write(data)
    return path


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find_all(node: ET.Element, name: str) -> list[ET.Element]:
    return [el for el in node.iter() if _local(el.tag) == name]


def _text(node: ET.Element, name: str) -> str:
    for el in node.iter():
        if _local(el.tag) == name and el.text:
            return el.text.strip()
    return ""


def _int(value: str | None) -> int:
    try:
        return int(value or 0)
    except ValueError:
        return 0


def parse_report(xml_text: str) -> dict[str, Any]:
    """Turn veraPDF's machine-readable report (--format mrr) into a short summary."""
    start = xml_text.find("<?xml")
    if start < 0:
        start = xml_text.find("<report")
    if start < 0:
        return {"error": "veraPDF returned no report. " + xml_text.strip()[:300]}
    try:
        root = ET.fromstring(xml_text[start:].encode("utf-8"))
    except ET.ParseError as exc:
        return {"error": f"Could not read veraPDF's report: {exc}"}

    reports = _find_all(root, "validationReport")
    if not reports:
        problem = _text(root, "exceptionMessage") or _text(root, "message")
        summary = next(iter(_find_all(root, "batchSummary")), None)
        if summary is not None and _int(summary.get("encrypted")):
            problem = "The PDF is encrypted, so it couldn't be checked. Encryption can also block screen readers."
        return {"error": problem or "veraPDF could not check this PDF."}

    report = reports[0]
    details = next(iter(_find_all(report, "details")), report)
    failed = []
    for rule in _find_all(report, "rule"):
        failed_checks = _int(rule.get("failedChecks"))
        if rule.get("status", "").lower() != "failed" and not failed_checks:
            continue
        clause = rule.get("clause", "")
        description = _text(rule, "description")
        messages = []
        for check in _find_all(rule, "check"):
            message = _text(check, "errorMessage") or _text(check, "context")
            if message and message not in messages:
                messages.append(message)
            if len(messages) >= MAX_EXAMPLES:
                break
        failed.append({
            "rule": f"{clause}-{rule.get('testNumber', '')}".strip("-"),
            "clause": clause,
            "specification": rule.get("specification", ""),
            "description": description,
            "failed_checks": failed_checks,
            "wcag": wcag_for(clause, description),
            "examples": messages,
        })
    failed.sort(key=lambda r: -r["failed_checks"])
    compliant = report.get("isCompliant", "").lower() == "true"
    return {
        "compliant": compliant,
        "profile": report.get("profileName", "PDF/UA-1"),
        "statement": report.get("statement", ""),
        "passed_rules": _int(details.get("passedRules")),
        "failed_rule_count": _int(details.get("failedRules")) or len(failed),
        "failed_checks": _int(details.get("failedChecks"))
        or sum(r["failed_checks"] for r in failed),
        "failed_rules": failed[:MAX_RULES],
    }


def run_verapdf(path: str, launcher: str) -> dict[str, Any]:
    """Run veraPDF's PDF/UA-1 check on one local file."""
    try:
        result = subprocess.run(
            [launcher, "--flavour", PROFILE, "--format", "mrr", path],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=VERAPDF_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return {"error": f"veraPDF took longer than {VERAPDF_TIMEOUT // 60} minutes; check this PDF by hand."}
    except OSError as exc:
        return {"error": f"Could not start veraPDF: {exc}"}
    parsed = parse_report(result.stdout)
    if "error" in parsed and result.stderr.strip():
        parsed["error"] += " " + result.stderr.strip().splitlines()[-1][:300]
    return parsed


def check_pdf(source: str, allow_local: bool = False) -> dict[str, Any]:
    """Check one PDF, given its web address (or, if allow_local, a file on this computer)."""
    launcher = find_verapdf()
    base = {"source": source, "tool": "veraPDF"}
    if not launcher:
        return {**base, "error": INSTALL_HELP, "skipped": True}
    parts = urllib.parse.urlsplit(source)
    if parts.scheme in ("http", "https") and parts.netloc:
        name = urllib.parse.unquote(parts.path.rsplit("/", 1)[-1]) or source
        with tempfile.TemporaryDirectory(prefix="a11y-pdf-") as folder:
            try:
                path = _download(source, folder)
            except (ValueError, OSError) as exc:
                return {**base, "file_name": name, "error": f"Couldn't download the PDF: {exc}"}
            result = run_verapdf(path, launcher)
    elif allow_local and os.path.isfile(os.path.expanduser(source)):
        path = os.path.expanduser(source)
        name = os.path.basename(path)
        result = run_verapdf(path, launcher)
    else:
        return {**base, "error": "Give the full web address of a PDF, starting with https://."}
    if "error" not in result:
        result["note"] = ("veraPDF checks only what a machine can check (PDF/UA-1). Reading "
                          "order, alt text quality and table structure still need a manual "
                          "check with a screen reader. WCAG numbers are approximate.")
    return {**base, "file_name": name, **result}


def check_pdf_bytes(data: bytes, file_name: str) -> dict[str, Any]:
    """Check a PDF uploaded from the browser page (its bytes and original file name)."""
    name = os.path.basename(file_name or "document.pdf")[:200] or "document.pdf"
    base = {"source": name, "file_name": name, "tool": "veraPDF", "uploaded": True}
    launcher = find_verapdf()
    if not launcher:
        return {**base, "error": INSTALL_HELP, "skipped": True}
    if len(data) > MAX_PDF_BYTES:
        return {**base, "error": f"PDF is larger than {MAX_PDF_BYTES // 1_000_000} MB; check it by hand."}
    if b"%PDF" not in data[:1024]:
        return {**base, "error": "That file isn't a PDF."}
    with tempfile.TemporaryDirectory(prefix="a11y-pdf-") as folder:
        path = os.path.join(folder, "document.pdf")
        with open(path, "wb") as handle:
            handle.write(data)
        result = run_verapdf(path, launcher)
    if "error" not in result:
        result["note"] = ("veraPDF checks only what a machine can check (PDF/UA-1). Reading "
                          "order, alt text quality and table structure still need a manual "
                          "check with a screen reader. WCAG numbers are approximate.")
    return {**base, **result}


def is_pdf_url(url: str) -> bool:
    """True when a URL's path ends in .pdf."""
    return urllib.parse.urlsplit(url).path.lower().endswith(".pdf")


if __name__ == "__main__":
    import json

    if len(sys.argv) != 2:
        sys.exit("Usage: python auditors/pdf_runner.py <PDF address or file>")
    print(json.dumps(check_pdf(sys.argv[1], allow_local=True), indent=2, ensure_ascii=False))
