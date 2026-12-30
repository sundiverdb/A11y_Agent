#!/usr/bin/env python3
"""Turn a finished site audit into a PDF report, in the same design as the one-page report.

The report is drawn by a11yagent.html itself (renderSiteFindings), in headless Chromium, so the
two reports share their wording, translations, WCAG tables and styles. Python gathers the
data: one finding per rule across the whole site, with the pages it was found on, a code
example and the screenshot taken where it first appeared.
"""

from __future__ import annotations

import base64
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

from batch import (BatchRun, aggregate_issues, aim_summary, documents_summary, page_row,
                   template_for)

PAGE = Path(__file__).resolve().parent / "a11yagent.html"
MAX_PAGES_LISTED = 10  # pages named under each finding; the CSVs have them all
REPORT_NAMES = {"en": "site-report.pdf", "fr": "rapport-site.pdf"}


def _data_url(run: BatchRun, rel: str | None) -> str | None:
    """Read a saved screenshot back as a data URL for the report page."""
    if not rel:
        return None
    path = (run.dir / rel).resolve()
    if run.dir.resolve() not in path.parents or not path.is_file():
        return None
    return "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _ok(result: Any) -> bool:
    return isinstance(result, dict) and not result.get("error")


def site_findings(run: BatchRun) -> list[dict[str, Any]]:
    """One entry per rule across the site, in page order, with pages, example and screenshot.

    axe and Lighthouse findings with the same rule id are merged, as in the one-page report.
    """
    found: dict[tuple[str, str], dict[str, Any]] = {}

    def entry(tool: str, rule: str, **fields: Any) -> dict[str, Any]:
        item = found.get((tool, rule))
        if item is None:
            item = found[(tool, rule)] = {"tool": tool, "rule": rule, "pages": [],
                                          "instances": 0, "example": None, "screenshot": None,
                                          "screenshot_page": None, **fields}
        return item

    for record in run.records():
        url = record["url"]
        axe = record.get("axe")
        if _ok(axe):
            for v in axe.get("violations") or []:
                item = entry("axe", v["id"], impact=v.get("impact"),
                             title=v.get("help") or v.get("description", ""),
                             description=v.get("description", ""),
                             help_url=v.get("help_url", ""), wcag=v.get("wcag") or [])
                item["pages"].append(url)
                item["instances"] += v.get("nodes", 0)
                if not item["example"] and v.get("examples"):
                    item["example"] = v["examples"][0]
                if not item["screenshot"] and v.get("screenshot_file"):
                    item["screenshot"] = _data_url(run, v["screenshot_file"])
                    item["screenshot_page"] = url
        lighthouse = record.get("lighthouse")
        if _ok(lighthouse):
            for f in lighthouse.get("accessibility_failures") or []:
                item = entry("lighthouse", f["id"], title=f.get("title", ""),
                             description=f.get("description", ""))
                item["pages"].append(url)
                item["instances"] += len(f.get("examples") or []) or 1
                if not item["example"] and f.get("examples"):
                    item["example"] = f["examples"][0]
        wave = record.get("wave")
        if _ok(wave) and (wave.get("status") or {}).get("success", True):
            for category in ("error", "contrast"):
                items = ((wave.get("categories") or {}).get(category) or {}).get("items") or {}
                for rule, w in items.items():
                    item = entry("wave", rule, category=category,
                                 title=w.get("description", rule), description=w.get("description", ""))
                    item["pages"].append(url)
                    item["instances"] += w.get("count", 0)

        asqatasun = record.get("asqatasun")
        if _ok(asqatasun):
            for f in asqatasun.get("failed_tests") or []:
                rule = f.get("test") or "unknown"
                item = entry("asqatasun", rule, title=f.get("title") or rule,
                             description=f.get("title", ""), help_url=f.get("help_url", ""),
                             wcag=f.get("wcag") or [])
                item["pages"].append(url)

    required = run.screenshot_required()
    for key, item in found.items():
        item["screenshot_required"] = required.get(key) == "yes"
    axe_rules = {rule for tool, rule in found if tool == "axe"}
    out = []
    for (tool, rule), item in found.items():
        if tool == "lighthouse" and rule in axe_rules:
            found[("axe", rule)]["also_lighthouse"] = True
            continue
        item["page_count"] = len(item["pages"])
        item["pages"] = item["pages"][:MAX_PAGES_LISTED]
        out.append(item)
    return out


def tool_summary(run: BatchRun) -> dict[str, Any]:
    """What each tool did across the site, for the summary table."""
    records = run.records()
    axe = [r["axe"] for r in records if _ok(r.get("axe"))]
    lighthouse = [r["lighthouse"] for r in records if _ok(r.get("lighthouse"))]
    wave = [r["wave"] for r in records if _ok(r.get("wave"))
            and (r["wave"].get("status") or {}).get("success", True)]
    out: dict[str, Any] = {}
    if "axe" in run.config()["tools"]:
        out["axe"] = {
            "pages": len(axe),
            "pages_with_violations": sum(1 for a in axe if a.get("violation_count")),
            "rules": len({v["id"] for a in axe for v in a.get("violations") or []}),
            "elements": sum(v.get("nodes", 0) for a in axe for v in a.get("violations") or []),
        }
    if "lighthouse" in run.config()["tools"]:
        scores = [(l.get("scores") or {}).get("accessibility") for l in lighthouse]
        scores = [s for s in scores if isinstance(s, (int, float))]
        out["lighthouse"] = {
            "pages": len(lighthouse),
            "average": round(sum(scores) / len(scores)) if scores else None,
            "audits": len({f["id"] for l in lighthouse for f in l.get("accessibility_failures") or []}),
        }
    if "wave" in run.config()["tools"]:
        def total(category: str) -> int:
            return sum(((w.get("categories") or {}).get(category) or {}).get("count", 0) or 0
                       for w in wave)
        out["wave"] = {"pages": len(wave), "errors": total("error"),
                       "contrast": total("contrast"), "alerts": total("alert"),
                       "aim": aim_summary(records, lowest=3)}
    if "asqatasun" in run.config()["tools"]:
        results = [r["asqatasun"] for r in records if _ok(r.get("asqatasun"))]
        marks = [a["mark"] for a in results if isinstance(a.get("mark"), (int, float))]
        out["asqatasun"] = {
            "pages": len(results),
            "average": round(sum(marks) / len(marks), 1) if marks else None,
            "tests": len({f.get("test") for a in results for f in a.get("failed_tests") or []}),
        }
    return out


def site_data(run: BatchRun) -> dict[str, Any]:
    """Everything renderSiteFindings needs, as plain JSON."""
    cfg = run.config()
    records = run.records()
    templates: dict[str, dict[str, int]] = defaultdict(
        lambda: {"pages": 0, "pages_with_axe_violations": 0, "pages_with_errors": 0})
    for row in map(page_row, records):
        item = templates[row["template"]]
        item["pages"] += 1
        item["pages_with_axe_violations"] += 1 if row["axe_violations"] else 0
        item["pages_with_errors"] += 1 if row["error"] else 0
    easy = []
    for record in records:
        checks = (record.get("axe") or {}).get("easy_checks")
        if checks:
            easy.append({"template": template_for(record["url"]), "url": record["url"],
                         "checks": [{**{k: v for k, v in c.items() if k != "screenshot_file"},
                                     "screenshot": _data_url(run, c.get("screenshot_file"))}
                                    for c in checks]})
    docs = run.pdf_records()
    first = (cfg["urls"] or cfg.get("pdf_urls") or [""])[0]
    return {
        "site": first, "pages_done": len({r["url"] for r in records}),
        "pages_total": len(cfg["urls"]), "tools": cfg["tools"],
        "evidence": bool(cfg.get("evidence")),
        "summary": tool_summary(run), "templates": dict(templates),
        "unique_issues": len(aggregate_issues(records)),
        "findings": site_findings(run), "easy_checks": easy,
        **({"documents": documents_summary(docs)} if docs else {}),
    }


def write_site_report(run: BatchRun, lang: str = "en", client_name: str = "",
                      client_logo: str | None = None) -> Path:
    """Draw the site report with a11yagent.html in headless Chromium and save it as a PDF.

    client_logo is an optional image data URL, as the page's logo picker produces.
    """
    from playwright.sync_api import sync_playwright

    lang = "fr" if lang == "fr" else "en"
    data = site_data(run)
    if client_logo and not str(client_logo).startswith("data:image/"):
        client_logo = None
    out = run.dir / REPORT_NAMES[lang]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.goto(PAGE.as_uri(), wait_until="load")
            page.evaluate("""([lang, data, name, logo, today]) => {
                setLang(lang);
                document.getElementById('client-name').value = name || '';
                clientLogoDataUrl = logo || null;
                updatePrintClient();
                renderSiteFindings(data, today);
            }""", [lang, data, client_name or "", client_logo, date.today().isoformat()])
            page.emulate_media(media="print")
            page.evaluate("() => document.fonts.ready")
            page.wait_for_timeout(300)
            page.pdf(path=str(out), format="Letter", print_background=True,
                     prefer_css_page_size=True, tagged=True, outline=True)
        finally:
            browser.close()
    return out
