#!/usr/bin/env python3
"""How long to let a page settle before checking it.

Pages keep changing after they load: themes fade text in, and scripts such as overlays
rewrite the page. Checking too early gives results that change from run to run. Every
tool waits this long after the page has loaded: axe and the Easy Checks in the browser,
and WAVE through its evaldelay setting.

Set A11Y_SETTLE_MS (environment or a11y_agent.env) to change it: 0 to 10000 milliseconds.
"""

from __future__ import annotations

import os

DEFAULT_SETTLE_MS = 2000
MAX_SETTLE_MS = 10_000  # WAVE's evaldelay limit


def settle_ms() -> int:
    """The wait in milliseconds, from A11Y_SETTLE_MS or the default, kept within 0 to 10000."""
    from auditors.pdf_runner import _env_file_value

    raw = os.environ.get("A11Y_SETTLE_MS") or _env_file_value("A11Y_SETTLE_MS")
    try:
        value = int(raw) if raw else DEFAULT_SETTLE_MS
    except ValueError:
        value = DEFAULT_SETTLE_MS
    return max(0, min(value, MAX_SETTLE_MS))
