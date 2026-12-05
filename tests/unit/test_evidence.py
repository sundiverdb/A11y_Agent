"""Evidence collected for the report: failing elements and Lighthouse snippets."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from auditors import axe_runner, lighthouse_runner  # noqa: E402


def test_axe_examples_keep_selector_html_and_fix() -> None:
    nodes = [{"target": ["main > button"], "html": "<button></button>",
              "failureSummary": "Fix any of the following:\n  Add text"}] * 5
    out = axe_runner._examples(nodes)
    assert len(out) == axe_runner.MAX_EXAMPLES
    assert out[0] == {"selector": "main > button", "html": "<button></button>",
                      "failure_summary": "Fix any of the following:\n  Add text"}


def test_axe_examples_trim_long_html_and_join_frames() -> None:
    out = axe_runner._examples([{"target": ["iframe", "#x"], "html": "a" * 900}])
    assert out[0]["selector"] == "iframe >> #x" and out[0]["html"].endswith("…")


def test_no_screenshot_for_page_level_or_framed_elements() -> None:
    class NoPage:
        def evaluate(self, *a):
            raise AssertionError("should not touch the page")
    assert axe_runner._screenshot(NoPage(), "html") is None
    assert axe_runner._screenshot(NoPage(), "iframe >> #x") is None


def test_lighthouse_examples() -> None:
    audit = {"details": {"items": [{"node": {"selector": "a.x", "snippet": "<a class=\"x\">",
                                             "explanation": "Fix this"}}, {"other": 1}]}}
    assert lighthouse_runner._lh_examples(audit) == [
        {"selector": "a.x", "html": "<a class=\"x\">", "failure_summary": "Fix this"}]


def test_easy_checks_are_vendored_with_credit() -> None:
    from auditors import easy_checks

    checks = easy_checks.load_checks()
    assert [c["id"] for c in checks] == ["title", "language", "headings", "image-alt",
                                         "color-contrast", "keyboard-focus", "skip-link",
                                         "form-field-labels", "required-fields"]
    assert all(c["code"].strip() and c["page"].startswith("https://www.w3.org/WAI/") for c in checks)
    credits = (easy_checks.VENDOR / "VENDORED.md").read_text(encoding="utf-8")
    for name in ("Kevin White", "Shawn Lawton Henry", "Paul Adam", "Hinderling Volkart",
                 "Ian Lloyd", "Jim Thatcher", "1017ec8"):
        assert name in credits
