#!/usr/bin/env python3
"""Run axe-core accessibility analysis on a URL via headless Playwright."""

from __future__ import annotations

import os
import re
from typing import Any, Collection

import netguard
from auditors.settle import settle_ms

AXE_CDN = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.0/axe.min.js"

PAGE_FACTS_JS = """() => {
  const robots = [...document.querySelectorAll('meta[name="robots" i]')]
    .map(m => m.content).join(' ');
  const links = [...document.querySelectorAll('a[href]')];
  return {
    title: document.title,
    lang: document.documentElement.getAttribute('lang') || '',
    h1_count: document.querySelectorAll('h1').length,
    images_missing_alt: document.querySelectorAll('img:not([alt])').length,
    noindex: /noindex/i.test(robots),
    has_accessibility_link: links.some(a =>
      /accessib/i.test(a.getAttribute('href')) || /accessib/i.test(a.textContent)),
    pdf_links: [...new Set(links.map(a => a.href)
      .filter(h => /^https?:/i.test(h) && /\\.pdf$/i.test(new URL(h).pathname)))].slice(0, 50),
  };
}"""


MAX_EXAMPLES = 3          # failing elements kept per violation
MAX_HTML = 500            # characters of HTML kept per element
MAX_SCREENSHOTS = 15      # violations that get a picture, in a single-page audit

# Outline the element, then report its box in page coordinates (or null if hidden).
_MARK_JS = """(sel) => {
  const el = document.querySelector(sel);
  if (!el) return null;
  el.scrollIntoView({block: 'center', inline: 'nearest'});
  const r = el.getBoundingClientRect();
  if (r.width < 1 || r.height < 1) return null;
  el.dataset.a11yOutline = el.style.outline || '';
  el.dataset.a11yOffset = el.style.outlineOffset || '';
  el.style.outline = '3px solid #d0021b';
  el.style.outlineOffset = '2px';
  return {x: r.left + window.scrollX, y: r.top + window.scrollY, w: r.width, h: r.height,
          pw: document.documentElement.scrollWidth, ph: document.documentElement.scrollHeight};
}"""
_UNMARK_JS = """(sel) => {
  const el = document.querySelector(sel);
  if (!el) return;
  el.style.outline = el.dataset.a11yOutline || '';
  el.style.outlineOffset = el.dataset.a11yOffset || '';
  delete el.dataset.a11yOutline; delete el.dataset.a11yOffset;
}"""


def _examples(nodes: list[dict[str, Any]]) -> list[dict[str, str]]:
    """The first few failing elements: CSS selector, HTML and axe's fix summary."""
    out = []
    for node in nodes[:MAX_EXAMPLES]:
        target = node.get("target") or []
        selector = " >> ".join(t if isinstance(t, str) else " ".join(t) for t in target)
        html = (node.get("html") or "").strip()
        if len(html) > MAX_HTML:
            html = html[:MAX_HTML] + "…"
        out.append({"selector": selector, "html": html,
                    "failure_summary": (node.get("failureSummary") or "").strip()})
    return out


def _screenshot(page: Any, selector: str) -> str | None:
    """A JPEG (as a data URL) of the element with a red outline and a little context."""
    import base64

    if not selector or " >> " in selector:  # skip elements inside iframes or shadow DOM
        return None
    if selector.split(":")[0].strip().lower() in ("html", "head", "body", "title", "meta"):
        return None  # page-level problems: a picture of the page wouldn't show anything
    try:
        box = page.evaluate(_MARK_JS, selector)
        if not box:
            return None
        # At least 480 x 160 around the element, for context; at most 1200 x 700.
        width = min(max(box["w"] + 48, 480), 1200)
        height = min(max(box["h"] + 48, 160), 700)
        x = max(0, min(box["x"] + box["w"] / 2 - width / 2, box["pw"] - width))
        y = max(0, min(box["y"] + min(box["h"], height) / 2 - height / 2, box["ph"] - height))
        width = min(width, box["pw"] - x)
        height = min(height, box["ph"] - y)
        if width < 8 or height < 8:
            return None
        image = page.screenshot(full_page=True, type="jpeg", quality=70, timeout=5000,
                                clip={"x": x, "y": y, "width": width, "height": height})
        return "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")
    except Exception:  # noqa: BLE001 - a missing picture must never break the audit
        return None
    finally:
        try:
            page.evaluate(_UNMARK_JS, selector)
        except Exception:  # noqa: BLE001
            pass


def _wcag_criteria(tags: list[str]) -> list[str]:
    """Convert axe tags such as wcag143 into success criteria such as 1.4.3."""
    found = []
    for tag in tags:
        match = re.fullmatch(r"wcag(\d)(\d)(\d+)", tag)
        if match:
            found.append(".".join(match.groups()))
    return found


def run_axe(url: str, screenshots: bool = False, easy_checks: bool = False,
            skip_screenshots: Collection[str] = ()) -> dict[str, Any]:
    """Navigate to url with headless Chromium, inject axe-core, return results.

    Each violation lists its first few failing elements (selector, HTML, fix summary).
    With screenshots, the first element of each violation is also photographed with a
    red outline. Site audits pass skip_screenshots, the rules already photographed on an
    earlier page, so each kind of problem gets one picture per site.
    With easy_checks, the W3C WAI Easy Checks bookmarklets are run too, each on a fresh load
    of the page, and photographed for manual review (see auditors/easy_checks.py).
    """
    try:
        from playwright.sync_api import sync_playwright
        from playwright.sync_api import TimeoutError as PlaywrightTimeout
    except ImportError:
        return {
            "error": (
                "playwright is not installed. Run:\n"
                "  pip install playwright\n"
                "  playwright install chromium"
            )
        }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, **netguard.browser_options())
            try:
                # bypass_csp: a site's Content-Security-Policy would otherwise block axe.
                page = browser.new_context(bypass_csp=True).new_page()
                response = page.goto(url, wait_until="load", timeout=30_000)
                # Let scripts, fade-ins and overlays finish, so results don't vary by run.
                page.wait_for_timeout(settle_ms())
                facts = page.evaluate(PAGE_FACTS_JS)
                status = response.status if response else None
                headers = response.headers if response else {}
                facts.update(
                    status=status,
                    final_url=page.url,
                    noindex=facts["noindex"]
                    or "noindex" in headers.get("x-robots-tag", "").lower(),
                )
                if status is not None and status >= 400:
                    return {"error": f"Page returned HTTP {status}", "page": facts}
                axe_path = os.environ.get("AXE_SCRIPT_PATH")
                if axe_path:
                    page.add_script_tag(path=axe_path)
                else:
                    page.add_script_tag(url=AXE_CDN)
                page.wait_for_function("typeof axe !== 'undefined'", timeout=10_000)
                raw = page.evaluate("() => axe.run()")
                pictures: dict[str, str] = {}
                if screenshots:
                    order = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3}
                    ranked = sorted((v for v in raw.get("violations", [])
                                     if v.get("id") not in skip_screenshots),
                                    key=lambda v: order.get(v.get("impact"), 4))
                    for v in ranked[:MAX_SCREENSHOTS]:
                        first = _examples(v.get("nodes", []))[:1]
                        shot = _screenshot(page, first[0]["selector"]) if first else None
                        if shot:
                            pictures[v["id"]] = shot
                easy: list[dict[str, Any]] | None = None
                if easy_checks:
                    from auditors.easy_checks import run_easy_checks
                    easy = run_easy_checks(page, url)
            finally:
                browser.close()
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}

    violations = raw.get("violations", [])
    return {
        "page": facts,
        "violation_count": len(violations),
        "violations": [
            {
                "id": v["id"],
                "impact": v.get("impact"),
                "description": v.get("description", ""),
                "help": v.get("help", ""),
                "help_url": v.get("helpUrl", ""),
                "tags": v.get("tags", []),
                "wcag": _wcag_criteria(v.get("tags", [])),
                "nodes": len(v.get("nodes", [])),
                "examples": _examples(v.get("nodes", [])),
                **({"screenshot": pictures[v["id"]]} if v["id"] in pictures else {}),
            }
            for v in violations
        ],
        "passes": len(raw.get("passes", [])),
        "incomplete": len(raw.get("incomplete", [])),
        "inapplicable": len(raw.get("inapplicable", [])),
        **({"easy_checks": easy} if easy is not None else {}),
    }
