"""Unit tests for the veraPDF runner (no Java or veraPDF needed)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from auditors import pdf_runner  # noqa: E402

REPORT = """INFO: some Java log line
<?xml version="1.0" encoding="utf-8"?>
<report>
  <jobs><job>
    <item size="1234"><name>/tmp/document.pdf</name></item>
    <validationReport jobEndStatus="normal" profileName="PDF/UA-1 validation profile"
        statement="PDF file is not compliant with Validation Profile requirements." isCompliant="false">
      <details passedRules="100" failedRules="3" passedChecks="900" failedChecks="14">
        <rule specification="ISO 14289-1:2014" clause="7.1" testNumber="3" status="failed" failedChecks="10">
          <description>Content shall be marked as Artifact or tagged as real content</description>
          <check status="failed"><context>root/page[0]</context>
            <errorMessage>Content is neither marked as Artifact nor tagged as real content</errorMessage></check>
          <check status="failed"><context>root/page[1]</context>
            <errorMessage>Content is neither marked as Artifact nor tagged as real content</errorMessage></check>
        </rule>
        <rule specification="ISO 14289-1:2014" clause="7.3" testNumber="1" status="failed" failedChecks="3">
          <description>Figure tags shall include an alternative representation or replacement text</description>
          <check status="failed"><context>root/figure[2]</context></check>
        </rule>
        <rule specification="ISO 14289-1:2014" clause="7.2" testNumber="34" status="failed" failedChecks="1">
          <description>Natural language for text in page content shall be determined</description>
        </rule>
        <rule specification="ISO 14289-1:2014" clause="7.4" testNumber="2" status="passed" failedChecks="0">
          <description>Headings nest properly</description>
        </rule>
      </details>
    </validationReport>
  </job></jobs>
  <batchSummary totalJobs="1" failedToParse="0" encrypted="0"/>
</report>"""


def test_parse_report_summarizes_failed_rules() -> None:
    out = pdf_runner.parse_report(REPORT)
    assert out["compliant"] is False
    assert out["failed_rule_count"] == 3 and out["failed_checks"] == 14
    first = out["failed_rules"][0]
    assert first["rule"] == "7.1-3" and first["failed_checks"] == 10
    assert first["examples"] == ["Content is neither marked as Artifact nor tagged as real content"]
    wcag = {r["rule"]: r["wcag"] for r in out["failed_rules"]}
    assert wcag == {"7.1-3": "1.3.1; 1.3.2", "7.3-1": "1.1.1", "7.2-34": "3.1.1; 3.1.2"}
    assert out["failed_rules"][1]["examples"] == ["root/figure[2]"]  # context when no message


def test_parse_report_compliant() -> None:
    xml = ('<report><jobs><job><validationReport isCompliant="true" profileName="PDF/UA-1">'
           '<details passedRules="106" failedRules="0" failedChecks="0"/></validationReport>'
           '</job></jobs></report>')
    out = pdf_runner.parse_report(xml)
    assert out["compliant"] is True and out["failed_rules"] == []


@pytest.mark.parametrize("xml,expected", [
    ('<report><jobs><job><taskException type="PARSE"><exceptionMessage>Bad file</exceptionMessage>'
     '</taskException></job></jobs></report>', "Bad file"),
    ('<report><jobs/><batchSummary encrypted="1"/></report>', "encrypted"),
    ("Error: Unable to access jarfile", "no report"),
])
def test_parse_report_problems(xml: str, expected: str) -> None:
    assert expected in pdf_runner.parse_report(xml)["error"]


def test_missing_verapdf_skips_without_downloading(monkeypatch) -> None:
    monkeypatch.setattr(pdf_runner, "find_verapdf", lambda: None)
    monkeypatch.setattr(pdf_runner, "_download", lambda *a: pytest.fail("should not download"))
    out = pdf_runner.check_pdf("https://a.test/guide.pdf")
    assert out["skipped"] and "veraPDF not found" in out["error"]


def test_find_verapdf_uses_configured_folder(tmp_path, monkeypatch) -> None:
    launcher = tmp_path / ("verapdf.bat" if pdf_runner.os.name == "nt" else "verapdf")
    launcher.write_text("")
    monkeypatch.setenv("VERAPDF_PATH", str(tmp_path))
    assert pdf_runner.find_verapdf() == str(launcher)
    monkeypatch.setenv("VERAPDF_PATH", str(tmp_path / "missing"))
    assert pdf_runner.find_verapdf() is None


def test_check_pdf_downloads_and_runs_the_full_path(monkeypatch) -> None:
    """The launcher's full path is what runs (Windows .bat files can't be found by name)."""
    launcher = r"C:\Users\x\verapdf\verapdf.bat"
    monkeypatch.setattr(pdf_runner, "find_verapdf", lambda: launcher)

    def fake_download(url, folder):
        path = Path(folder) / "document.pdf"
        path.write_bytes(b"%PDF-1.7")
        return str(path)

    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"], seen["kw"] = cmd, kw
        return subprocess.CompletedProcess(cmd, 1, REPORT, "")

    monkeypatch.setattr(pdf_runner, "_download", fake_download)
    monkeypatch.setattr(pdf_runner.subprocess, "run", fake_run)
    out = pdf_runner.check_pdf("https://a.test/docs/Price%20List.pdf")
    assert seen["cmd"][:5] == [launcher, "--flavour", "ua1", "--format", "mrr"]
    assert seen["kw"]["encoding"] == "utf-8"
    assert out["file_name"] == "Price List.pdf" and out["compliant"] is False
    assert "manual" in out["note"]


def test_local_files_only_when_allowed(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(pdf_runner, "find_verapdf", lambda: "verapdf")
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1.7")
    assert "https://" in pdf_runner.check_pdf(str(pdf))["error"]
    monkeypatch.setattr(pdf_runner, "run_verapdf", lambda path, launcher: {"compliant": True})
    assert pdf_runner.check_pdf(str(pdf), allow_local=True)["compliant"] is True


def test_download_rejects_non_pdf(tmp_path, monkeypatch) -> None:
    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n):
            return b"<html>not a pdf</html>"

    monkeypatch.setattr(pdf_runner.urllib.request, "urlopen", lambda *a, **k: Resp())
    with pytest.raises(ValueError, match="didn't return a PDF"):
        pdf_runner._download("https://a.test/x.pdf", str(tmp_path))


def test_is_pdf_url() -> None:
    assert pdf_runner.is_pdf_url("https://a.test/files/Guide.PDF?v=3")
    assert not pdf_runner.is_pdf_url("https://a.test/pdf-guide")


def test_check_pdf_bytes(monkeypatch) -> None:
    monkeypatch.setattr(pdf_runner, "find_verapdf", lambda: "verapdf")
    seen = {}

    def fake_run(path, launcher):
        seen["data"] = Path(path).read_bytes()
        return {"compliant": True}

    monkeypatch.setattr(pdf_runner, "run_verapdf", fake_run)
    out = pdf_runner.check_pdf_bytes(b"%PDF-1.7 hi", "../../Menu.pdf")
    assert out["compliant"] and out["file_name"] == "Menu.pdf" and seen["data"] == b"%PDF-1.7 hi"
    assert "isn't a PDF" in pdf_runner.check_pdf_bytes(b"<html>", "x.pdf")["error"]
