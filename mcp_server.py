#!/usr/bin/env python3
"""MCP server exposing the accessibility auditors to Claude and other MCP clients.

Run over stdio by an MCP client:  python /path/to/A11y_Agent/mcp_server.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp.server.mcpserver import MCPServer  # noqa: E402

import act  # noqa: E402
import wave_credits  # noqa: E402
from batch import (  # noqa: E402
    BatchManager, default_runners, expand_sitemap, validate_tools, validate_url,
)

server = MCPServer(
    "a11y-agent",
    instructions=(
        "Automated accessibility audits with axe-core, WAVE, Lighthouse and Asqatasun (RGAA), "
        "and PDF checks with "
        "veraPDF (PDF/UA-1). Use audit_url for one page and check_pdf for one PDF. For many "
        "pages use start_batch_audit (it also checks the PDFs the pages link to), then poll "
        "get_batch_status and read get_batch_report; make_site_report then writes a PDF report "
        "with screenshots the user can read through. WAVE uses paid credits, so keep its per-template sampling unless "
        "the user asks otherwise; check_wave_credits shows the balance. Automated results "
        "cover only part of WCAG: never present a "
        "clean result as conformance. For the checks automation misses, use list_access_topics "
        "and get_access_consideration (Microsoft's Accessibility Considerations Toolkit) to plan "
        "manual and assistive-technology checks; follow the safeguards they return, and report "
        "anything resting on an unverified assumption as a manual check, not a finding."
    ),
)
manager = BatchManager()


def _audit_one(url: str, tools: list[str]) -> dict[str, Any]:
    runners = default_runners()
    return {"url": url, **{tool: runners[tool](url) for tool in tools}}


@server.tool()
async def audit_url(url: str, tools: list[str] | None = None) -> dict[str, Any]:
    """Audit one page. Tools: axe (default), wave (uses paid credits), lighthouse, asqatasun.

    asqatasun runs an RGAA audit on the self-hosted Asqatasun server and can take minutes.
    Each failed test has its number, official French title and a link (help_url).
    """
    clean = validate_url(url)
    chosen = validate_tools(tools or ["axe"])
    return await asyncio.to_thread(_audit_one, clean, chosen)


@server.tool()
async def start_batch_audit(
    urls: list[str] | None = None,
    sitemap_url: str | None = None,
    tools: list[str] | None = None,
    delay_seconds: float = 2.0,
    sampled_tools_per_template: int = 1,
    check_pdfs: bool = True,
) -> dict[str, Any]:
    """Start a background audit of a URL list or a sitemap, and return its run ID.

    Axe runs on every page. WAVE, Lighthouse and Asqatasun run on the first
    sampled_tools_per_template pages of each template; use 0 to run them on all pages.
    The result's planned_requests shows how many requests each tool will make.
    Only one audit runs at a time. If another is going, this one is queued (state
    "queued", with a message saying what it waits for) and starts on its own afterwards;
    start several sites in a row and they run one after another.
    With check_pdfs, PDFs linked from the pages (found by axe) and PDFs in the list are
    checked with veraPDF after the pages; the report then has a "documents" section.
    """
    page_urls = list(urls or [])
    if sitemap_url:
        page_urls += await asyncio.to_thread(expand_sitemap, sitemap_url)
    result = manager.create(page_urls, tools or ["axe"], delay_seconds,
                            sampled_tools_per_template, check_pdfs)
    warning = wave_credits.budget_warning(result.get("planned_requests", {}).get("wave", 0))
    if warning:
        result["wave_credit_warning"] = warning
    return result


@server.tool()
async def check_pdf(source: str) -> dict[str, Any]:
    """Check one PDF for accessibility with veraPDF (PDF/UA-1, the machine-checkable part).

    source is a PDF's web address, or the path of a PDF on this computer. Results list the
    failed PDF/UA rules with approximate WCAG criteria. Report them as automated findings
    to confirm: reading order, alt text quality and table structure need a manual check
    with a screen reader (NVDA, JAWS or VoiceOver), or with PAC on Windows.
    """
    from auditors.pdf_runner import check_pdf as run_check

    return await asyncio.to_thread(run_check, source.strip(), True)


@server.tool()
async def check_wave_credits(live: bool = False) -> dict[str, Any]:
    """Show the WAVE API credit balance.

    By default this returns the balance saved from the last WAVE request, which costs nothing.
    WAVE has no free balance check, so live=True makes a small WAVE request (reporttype 1 on
    https://example.com), which uses credits. Ask the user before passing live=True.
    """
    if live:
        from auditors.wave_runner import run_wave

        response = await asyncio.to_thread(run_wave, "https://example.com", "1")
        if "error" in response:
            return {"error": response["error"], "last_known": wave_credits.load()}
    state = wave_credits.load()
    if state is None:
        return {"credits_remaining": None,
                "note": "No WAVE request has been saved yet. Run any WAVE audit, or call "
                        "this tool with live=True (uses credits)."}
    return {**state, "source": "live check" if live else "saved from the last WAVE request",
            "note": "credits_per_request is estimated from the change between the last two "
                    "WAVE requests."}


@server.tool()
def get_batch_status(run_id: str) -> dict[str, Any]:
    """Show a batch run's state and progress."""
    return manager.get(run_id).status()


@server.tool()
def get_batch_report(run_id: str, top_issues: int = 20) -> dict[str, Any]:
    """Summarize results by template and issue, and write pages.csv and issues.csv.

    When the run used WAVE, wave_credits_remaining is the balance after its last WAVE request,
    and wave_aim gives WAVE's AIM score (1 to 10 against the WebAIM Million home pages, 5 about
    average): the average, the range and the lowest pages. It is automated only, not conformance.
    """
    report = manager.get(run_id).report(top_issues)
    if "wave" in report.get("tools", []):
        state = wave_credits.load()
        if state and state.get("credits_remaining") is not None:
            report["wave_credits_remaining"] = state["credits_remaining"]
    return report


@server.tool()
async def make_site_report(run_id: str, lang: str = "en", client_name: str = "") -> dict[str, Any]:
    """Write a finished site audit's PDF report into its results folder and return the path.

    The report has a summary, then one finding per issue across the site (pages it was
    found on, a code example and a screenshot from the first page with it), then the W3C
    Easy Checks run on one page of each page type. lang is "en" or "fr".
    """
    from site_report import write_site_report

    run = manager.get(run_id)
    if run.thread and run.thread.is_alive():
        raise RuntimeError("This site audit is still running. Make the report when it ends.")
    path = await asyncio.to_thread(write_site_report, run, lang, client_name)
    return {"path": str(path)}


@server.tool()
def stop_batch_audit(run_id: str) -> dict[str, Any]:
    """Stop a batch run after its current page. Saved results are kept."""
    return manager.stop(run_id)


@server.tool()
def resume_batch_audit(run_id: str, delay_seconds: float | None = None) -> dict[str, Any]:
    """Continue a stopped, paused or interrupted run, skipping pages already saved."""
    return manager.resume(run_id, delay_seconds)


@server.tool()
def list_batch_audits() -> list[dict[str, Any]]:
    """List saved batch runs and their progress."""
    return manager.list()


@server.tool()
def list_access_topics() -> list[dict[str, str]]:
    """List the access topics in Microsoft's Accessibility Considerations Toolkit.

    Topics follow EN 301 549 functional performance statements (e.g. keyboard-interaction,
    nonvisual-access, visual-adaptation). Pass an alias to get_access_consideration.
    """
    return act.list_topics()


@server.tool()
def get_access_consideration(alias: str) -> str:
    """Return one toolkit topic: checklist, assistive-tech models, exploration strategies and
    interaction contexts, with shared guidance merged in and the required safeguards and notices.
    """
    return act.topic_context(alias)


@server.tool()
def get_evaluation_guide(name: str | None = None) -> str | list[str]:
    """Return a toolkit methodology or heuristics document, such as
    'heuristics/severity' or 'methodology/confidence-gate'. With no name, list the documents."""
    return act.guide(name) if name else act.list_guides()


@server.tool()
def get_wcag_criterion(number: str) -> str:
    """Return the text of one WCAG 2.2 success criterion, e.g. '2.4.11', to annotate a finding."""
    return act.wcag_criterion(number)


if __name__ == "__main__":
    server.run()
