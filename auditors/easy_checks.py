#!/usr/bin/env python3
"""Run the W3C WAI Easy Checks bookmarklets on a page and photograph each result.

The bookmarklets are W3C's, used unchanged (see vendor/w3c-easy-checks/VENDORED.md for the
full credits): Easy Checks – A First Review of Web Accessibility, W3C WAI, edited by Kevin
White and Shawn Lawton Henry; bookmarklets adapted by Kevin White from work by Paul Adam,
Hinderling Volkart, Ian Lloyd and Jim Thatcher.

Each check runs on a freshly loaded copy of the page, like clicking the bookmarklet, and
the result is a screenshot for a person to review: these checks need human judgement.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

from auditors.settle import settle_ms

VENDOR = Path(__file__).resolve().parent.parent / "vendor" / "w3c-easy-checks"
CREDIT = ("W3C WAI Easy Checks (https://www.w3.org/WAI/test-evaluate/easy-checks/). "
          "Bookmarklets adapted by Kevin White (W3C) from work by Paul Adam, Hinderling Volkart, "
          "Ian Lloyd and Jim Thatcher.")
MAX_SHOT_HEIGHT = 2400  # px of the page kept in each screenshot

# Prepare the page without changing what it means, so the bookmarklets can read it:
# the form-labels bookmarklet reads every field's type attribute, which <textarea>, <select>
# and <input> with the default type don't have, and it stops with an error on those.
_PREPARE = {
    "form-field-labels": """() => {
      for (const el of document.querySelectorAll('input:not([type])')) el.setAttribute('type', 'text');
      for (const el of document.querySelectorAll('textarea:not([type]), select:not([type])'))
        el.setAttribute('type', el.localName);
    }""",
}


def load_checks() -> list[dict[str, Any]]:
    """The checks, in W3C's order, with their code."""
    checks = json.loads((VENDOR / "checks.json").read_text(encoding="utf-8"))
    for check in checks:
        check["code"] = (VENDOR / f"{check['id']}.js").read_text(encoding="utf-8")
    return checks


def _shot(page: Any) -> str:
    height = page.evaluate("() => document.documentElement.scrollHeight")
    width = page.viewport_size["width"] if page.viewport_size else 1280
    image = page.screenshot(full_page=True, type="jpeg", quality=70, timeout=15000,
                            clip={"x": 0, "y": 0, "width": width,
                                  "height": max(200, min(height, MAX_SHOT_HEIGHT))})
    return "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")


def run_easy_checks(page: Any, url: str, timeout_ms: int = 30000) -> list[dict[str, Any]]:
    """Run each Easy Check on a fresh load of url and return a screenshot per check."""
    results = []
    page.on("dialog", lambda dialog: dialog.dismiss())
    for check in load_checks():
        item = {"id": check["id"], "title": check["title"].replace(" - Easy Checks", ""),
                "page": check["page"]}
        try:
            page.goto(url, wait_until="load", timeout=timeout_ms)
            page.wait_for_timeout(settle_ms())  # let the page finish changing first
            page.evaluate("() => window.scrollTo(0, 0)")
            if check["id"] in _PREPARE:
                page.evaluate(_PREPARE[check["id"]])
            page.evaluate("(code) => { (0, eval)(code); }", check["code"])
            page.wait_for_timeout(800)
            if check["id"] == "title":
                item["value"] = page.title()
            elif check["id"] == "language":
                item["value"] = page.evaluate("() => document.documentElement.lang || ''")
            item["screenshot"] = _shot(page)
        except Exception as exc:  # noqa: BLE001 - one check must not stop the others
            item["error"] = f"{type(exc).__name__}: {str(exc).splitlines()[0][:200]}"
        results.append(item)
    return results
