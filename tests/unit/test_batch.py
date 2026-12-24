"""Unit tests for the batch audit engine."""

from __future__ import annotations

import csv
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import batch  # noqa: E402
from origins import origin_allowed  # noqa: E402


def wait(run: batch.BatchRun) -> None:
    """Wait for a run's thread to finish."""
    deadline = time.time() + 10
    while run.thread and run.thread.is_alive() and time.time() < deadline:
        time.sleep(0.01)


@pytest.fixture(autouse=True)
def runs_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep each test's runs in a temporary folder."""
    monkeypatch.setenv("A11Y_AGENT_RUNS", str(tmp_path))
    monkeypatch.setattr(batch, "MIN_DELAY_SECONDS", 0)


def axe_ok(url: str) -> dict[str, Any]:
    """Return one shared violation for any URL."""
    return {"page": {"status": 200, "title": "=cmd()"}, "violation_count": 1, "incomplete": 0,
            "violations": [{"id": "image-alt", "impact": "critical", "nodes": 2,
                            "wcag": ["1.1.1"], "description": "d", "help_url": "h"}]}


@pytest.mark.parametrize("url,expected", [
    ("https://x.com/", "home"), ("https://x.com/products/a", "products"),
    ("https://x.com/collections/a/products/b", "products"),
    ("https://x.com/blogs/news", "blogs/landing"), ("https://x.com/blogs/news/a", "blogs/article"),
    ("https://x.com/about", "root-page"),
])
def test_template_for(url: str, expected: str) -> None:
    """Templates come from the URL path."""
    assert batch.template_for(url) == expected


def test_expand_sitemap_follows_same_host_only() -> None:
    """Child sitemaps on other hosts are ignored, and entities are decoded."""
    pages = {
        "https://x.com/sitemap.xml": "<sitemapindex><sitemap><loc>https://x.com/a.xml?f=1&amp;t=2"
        "</loc></sitemap><sitemap><loc>https://evil.com/b.xml</loc></sitemap></sitemapindex>",
        "https://x.com/a.xml?f=1&t=2": "<urlset><url><loc>https://x.com/p</loc><image:image>"
        "<image:loc>https://cdn.com/i.png</image:loc></image:image></url></urlset>",
    }
    assert batch.expand_sitemap("https://x.com/sitemap.xml", pages.__getitem__) == [
        "https://x.com/p"]


def test_plan_samples_wave_per_template() -> None:
    """WAVE runs once per template by default and everywhere when set to 0."""
    urls = ["https://x.com/products/a", "https://x.com/products/b", "https://x.com/"]
    plan = batch.plan_tools(urls, ["axe", "wave"], 1)
    assert plan[urls[0]] == ["axe", "wave"] and plan[urls[1]] == ["axe"]
    assert plan[urls[2]] == ["axe", "wave"]
    assert "wave" in batch.plan_tools(urls, ["axe", "wave"], 0)[urls[1]]


def test_rejects_bad_input() -> None:
    """File URLs, unknown tools and unsafe run IDs are refused."""
    with pytest.raises(ValueError):
        batch.validate_url("file:///etc/passwd")
    with pytest.raises(ValueError):
        batch.validate_tools(["nope"])
    with pytest.raises(ValueError):
        batch.BatchRun("../../etc")


def test_run_exports_escaped_csv_and_groups_issues() -> None:
    """A run groups one rule across pages and neutralizes formula-like titles."""
    manager = batch.BatchManager(runners={"axe": axe_ok})
    urls = ["https://x.com/products/a", "https://x.com/pages/b"]
    started = manager.create(urls, ["axe"], 0, 1)
    run = manager.get(started["run_id"])
    wait(run)
    report = run.report()
    assert report["state"] == "finished" and report["pages_done"] == 2
    assert report["unique_issues"] == 1 and report["top_issues"][0]["pages_affected"] == 2
    with open(report["files"]["pages"], encoding="utf-8-sig") as handle:
        assert next(csv.DictReader(handle))["title"] == "'=cmd()"


def test_resume_skips_saved_pages() -> None:
    """A resumed run audits only pages without saved results."""
    calls: list[str] = []

    def runner(url: str) -> dict[str, Any]:
        calls.append(url)
        return axe_ok(url)

    manager = batch.BatchManager(runners={"axe": runner})
    urls = ["https://x.com/a", "https://x.com/b"]
    run_id = manager.create(urls[:2], ["axe"], 0, 1)["run_id"]
    run = manager.get(run_id)
    wait(run)
    lines = run.results_path.read_text().splitlines()
    run.results_path.write_text(lines[0] + "\n")
    calls.clear()
    manager.resume(run_id)
    wait(run)
    assert len(calls) == 1 and run.status()["pages_done"] == 2


def test_pauses_when_site_blocks() -> None:
    """Repeated blocks pause the run without saving those pages."""
    def blocked(url: str) -> dict[str, Any]:
        return {"error": "HTTP 429", "page": {"status": 429}}

    manager = batch.BatchManager(runners={"axe": blocked}, retry_wait=0)
    urls = [f"https://x.com/p{i}" for i in range(8)]
    run = manager.get(manager.create(urls, ["axe"], 0, 1)["run_id"])
    wait(run)
    status = run.status()
    assert status["state"] == "paused" and status["pages_done"] == 0


def test_one_tool_crash_does_not_end_run() -> None:
    """An exception is recorded against the page and the run continues."""
    def boom(url: str) -> dict[str, Any]:
        raise RuntimeError("bad page")

    manager = batch.BatchManager(runners={"axe": boom})
    run = manager.get(manager.create(["https://x.com/a", "https://x.com/b"], ["axe"], 0, 1)[
        "run_id"])
    wait(run)
    assert run.status()["pages_done"] == 2
    assert "bad page" in batch.page_row(run.records()[0])["error"]


@pytest.mark.parametrize("origin,allowed", [
    (None, True), ("null", True), ("http://localhost:3000", True),
    ("https://evil.com", False), ("http://localhost.evil.com", False),
])
def test_origin_allowed(origin: str | None, allowed: bool) -> None:
    """Only local origins may call the HTTP servers."""
    assert origin_allowed(origin) is allowed


def axe_with_pdfs(url: str) -> dict[str, Any]:
    """Every page links to the same price list; the about page also links to a menu."""
    links = ["https://cdn.x.com/files/prices.pdf"]
    if url.endswith("/about"):
        links.append("https://x.com/menu.pdf")
    return {**axe_ok(url), "page": {"status": 200, "pdf_links": links}}


def pdf_fake(calls: list[str]):
    def check(url: str) -> dict[str, Any]:
        calls.append(url)
        if "menu" in url:
            return {"source": url, "file_name": "menu.pdf", "compliant": True,
                    "failed_rule_count": 0, "failed_checks": 0, "failed_rules": []}
        return {"source": url, "file_name": "prices.pdf", "compliant": False,
                "failed_rule_count": 1, "failed_checks": 4, "failed_rules": [
                    {"rule": "7.3-1", "description": "Figures need alt text", "wcag": "1.1.1",
                     "failed_checks": 4, "examples": []}]}
    return check


def test_pdfs_found_on_pages_are_checked_once() -> None:
    """Linked PDFs (and PDFs in the URL list) are checked after the pages, once each."""
    calls: list[str] = []
    manager = batch.BatchManager(runners={"axe": axe_with_pdfs, "pdf": pdf_fake(calls)})
    urls = ["https://x.com/a", "https://x.com/about", "https://x.com/guide.PDF"]
    started = manager.create(urls, ["axe"], 0, 1)
    assert started["pages_total"] == 2  # the PDF isn't opened as a page
    run = manager.get(started["run_id"])
    wait(run)
    assert sorted(calls) == ["https://cdn.x.com/files/prices.pdf", "https://x.com/guide.PDF",
                             "https://x.com/menu.pdf"]
    report = run.report()
    assert report["state"] == "finished" and report["pdfs_done"] == 3
    docs = report["documents"]
    assert docs["checked"] == 3 and docs["passed"] == 1 and docs["failed"] == 2
    assert docs["top_rules"][0] == {"rule": "7.3-1", "description": "Figures need alt text",
                                    "wcag": "1.1.1", "documents": 2, "failed_checks": 8}
    with open(report["files"]["documents"], encoding="utf-8-sig") as handle:
        rows = {r["pdf_url"]: r for r in csv.DictReader(handle)}
    assert rows["https://cdn.x.com/files/prices.pdf"]["found_on"] == "https://x.com/a"
    assert rows["https://x.com/guide.PDF"]["found_on"] == "sitemap"
    assert rows["https://x.com/menu.pdf"]["result"] == "passed automated checks"


def test_missing_verapdf_noted_once() -> None:
    """Without veraPDF the run notes it once and still finishes."""
    calls: list[str] = []

    def missing(url: str) -> dict[str, Any]:
        calls.append(url)
        return {"source": url, "error": "veraPDF not found, so PDFs were not checked.",
                "skipped": True}

    manager = batch.BatchManager(runners={"axe": axe_with_pdfs, "pdf": missing})
    run = manager.get(manager.create(["https://x.com/about"], ["axe"], 0, 1)["run_id"])
    wait(run)
    report = run.report()
    assert len(calls) == 1 and report["state"] == "finished"
    assert "veraPDF not found" in report["documents"]["skipped_reason"]


def test_pdf_checks_can_be_turned_off() -> None:
    """check_pdfs=False skips PDFs entirely."""
    calls: list[str] = []
    manager = batch.BatchManager(runners={"axe": axe_with_pdfs, "pdf": pdf_fake(calls)})
    started = manager.create(["https://x.com/about"], ["axe"], 0, 1, check_pdfs=False)
    run = manager.get(started["run_id"])
    wait(run)
    assert calls == [] and "documents" not in run.report() and "pdfs_found" not in run.status()


def test_second_site_waits_in_queue_then_runs() -> None:
    """A run started while another is going is queued, says why, and starts on its own."""
    gate = threading.Event()

    def slow_axe(url: str) -> dict[str, Any]:
        if "first" in url:
            gate.wait(5)
        return axe_ok(url)

    manager = batch.BatchManager(runners={"axe": slow_axe})
    first = manager.create(["https://first.test/a", "https://first.test/b"], ["axe"], 0, 1,
                           check_pdfs=False)
    second = manager.create(["https://second.test/a"], ["axe"], 0, 1, check_pdfs=False)
    third = manager.create(["https://third.test/a"], ["axe"], 0, 1, check_pdfs=False)
    assert second["state"] == "queued" and first["run_id"] in second["message"]
    assert third["state"] == "queued"
    manager.stop(third["run_id"])  # taking one out of the queue
    gate.set()
    wait(manager.get(first["run_id"]))
    deadline = time.time() + 5
    run2 = manager.get(second["run_id"])
    while time.time() < deadline and run2.status()["state"] != "finished":
        time.sleep(0.02)
    assert run2.status()["state"] == "finished"
    assert manager.get(third["run_id"]).status()["state"] == "stopped"


JPEG = "data:image/jpeg;base64,/9j/4AAQSkZJRg=="  # a few bytes are enough for these tests


def test_easy_check_pages_one_per_type() -> None:
    """The Easy Checks run on the first page of each page type, up to the limit."""
    urls = ["https://x.com/", "https://x.com/products/a", "https://x.com/products/b",
            "https://x.com/blogs/news/a", "https://x.com/about"]
    assert batch.easy_check_pages(urls) == [urls[0], urls[1], urls[3], urls[4]]
    assert batch.easy_check_pages(urls, limit=2) == urls[:2]


def test_evidence_saved_once_per_rule_and_easy_checks_on_sample() -> None:
    """Screenshots go to files, each rule is photographed once, and Easy Checks run per type."""
    calls: list[dict[str, Any]] = []

    def axe(url: str, screenshots: bool = False, easy_checks: bool = False,
            skip_screenshots: Any = ()) -> dict[str, Any]:
        calls.append({"url": url, "easy": easy_checks, "skip": set(skip_screenshots)})
        result = axe_ok(url)
        if "image-alt" not in skip_screenshots:
            result["violations"][0]["screenshot"] = JPEG
        if easy_checks:
            result["easy_checks"] = [{"id": "title", "title": "Page Title", "page": "p",
                                      "screenshot": JPEG}]
        return result

    urls = ["https://x.com/products/a", "https://x.com/products/b", "https://x.com/about"]
    manager = batch.BatchManager(runners={"axe": axe})
    run = manager.get(manager.create(urls, ["axe"], 0, 1, check_pdfs=False)["run_id"])
    wait(run)
    assert [c["easy"] for c in calls] == [True, False, True]
    assert calls[0]["skip"] == set() and calls[1]["skip"] == {"image-alt"}
    files = sorted(p.name for p in run.evidence_dir.iterdir())
    assert files == ["easy-products-title.jpg", "easy-root-page-title.jpg", "rule-image-alt.jpg"]
    first = run.records()[0]["axe"]
    assert "screenshot" not in first["violations"][0]
    assert first["violations"][0]["screenshot_file"] == "evidence/rule-image-alt.jpg"
    assert first["easy_checks"][0]["screenshot_file"] == "evidence/easy-products-title.jpg"


def test_site_findings_group_by_rule_and_merge_lighthouse() -> None:
    """One finding per rule across the site, with pages, a screenshot and Lighthouse merged."""
    import site_report

    def axe(url: str, screenshots: bool = False, easy_checks: bool = False,
            skip_screenshots: Any = ()) -> dict[str, Any]:
        result = axe_ok(url)
        result["violations"][0]["examples"] = [{"selector": "img", "html": "<img>"}]
        if "image-alt" not in skip_screenshots:
            result["violations"][0]["screenshot"] = JPEG
        return result

    def lighthouse(url: str) -> dict[str, Any]:
        return {"scores": {"accessibility": 80}, "accessibility_failures": [
            {"id": "image-alt", "title": "t"}, {"id": "lh-only", "title": "L", "description": "d"}]}

    urls = [f"https://x.com/p{i}" for i in range(12)]
    manager = batch.BatchManager(runners={"axe": axe, "lighthouse": lighthouse})
    run = manager.get(manager.create(urls, ["axe", "lighthouse"], 0, 0, check_pdfs=False)["run_id"])
    wait(run)
    found = {f["rule"]: f for f in site_report.site_findings(run)}
    assert set(found) == {"image-alt", "lh-only"}
    alt = found["image-alt"]
    assert alt["also_lighthouse"] and alt["page_count"] == 12 and len(alt["pages"]) == 10
    assert alt["instances"] == 24 and alt["screenshot"].startswith("data:image/jpeg;base64,")
    assert alt["screenshot_page"] == urls[0]
    data = site_report.site_data(run)
    assert data["summary"]["lighthouse"]["average"] == 80
    assert data["summary"]["axe"] == {"pages": 12, "pages_with_violations": 12, "rules": 1,
                                      "elements": 24}


def test_wave_aim_in_pages_csv_and_report() -> None:
    """WAVE's AIM score goes into pages.csv and the report averages it and names the lowest."""
    scores = {"https://x.com/a": 4.6, "https://x.com/b": 5.6, "https://x.com/c": 5.2}

    def wave(url: str) -> dict[str, Any]:
        return {"status": {"success": True}, "statistics": {"AIMscore": scores[url]},
                "categories": {}}

    manager = batch.BatchManager(runners={"axe": axe_ok, "wave": wave})
    run = manager.get(manager.create(list(scores), ["axe", "wave"], 0, 0, check_pdfs=False)["run_id"])
    wait(run)
    assert [batch.page_row(r)["wave_aim"] for r in run.records()] == [4.6, 5.6, 5.2]
    aim = run.report()["wave_aim"]
    assert aim["average"] == 5.1 and aim["lowest_score"] == 4.6 and aim["highest_score"] == 5.6
    assert aim["lowest_pages"][0] == {"url": "https://x.com/a", "aim": 4.6}
    assert "wave_aim" in (run.dir / "pages.csv").read_text().splitlines()[0]


def test_issues_csv_screenshot_columns_keep_edits() -> None:
    """issues.csv names the screenshot, defaults screenshot_required to no, and keeps edits."""
    import csv as _csv

    import site_report

    def axe(url: str, screenshots: bool = False, easy_checks: bool = False,
            skip_screenshots: Any = ()) -> dict[str, Any]:
        result = axe_ok(url)
        if "image-alt" not in skip_screenshots:
            result["violations"][0]["screenshot"] = JPEG
        return result

    def wave(url: str) -> dict[str, Any]:
        return {"status": {"success": True}, "categories": {"error": {"count": 1, "items": {
            "alt_missing": {"id": "alt_missing", "count": 1, "description": "Missing alt"}}}}}

    manager = batch.BatchManager(runners={"axe": axe, "wave": wave})
    run = manager.get(manager.create(["https://x.com/a"], ["axe", "wave"], 0, 0,
                                     check_pdfs=False)["run_id"])
    wait(run)
    path = run.dir / "issues.csv"

    def read() -> dict[str, dict[str, str]]:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            return {r["rule"]: r for r in _csv.DictReader(handle)}

    rows = read()
    assert rows["image-alt"]["screenshot"] == "evidence/rule-image-alt.jpg"
    assert rows["alt_missing"]["screenshot"] == ""
    assert {r["screenshot_required"] for r in rows.values()} == {"no"}

    # Someone marks the WAVE finding in a spreadsheet; the next export keeps it.
    edited = list(read().values())
    for row in edited:
        if row["rule"] == "alt_missing":
            row["screenshot_required"] = "Yes"
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = _csv.DictWriter(handle, fieldnames=list(edited[0]))
        writer.writeheader()
        writer.writerows(edited)
    run.export()
    assert read()["alt_missing"]["screenshot_required"] == "yes"
    found = {f["rule"]: f for f in site_report.site_findings(run)}
    assert found["alt_missing"]["screenshot_required"] is True
    assert found["image-alt"]["screenshot_required"] is False
