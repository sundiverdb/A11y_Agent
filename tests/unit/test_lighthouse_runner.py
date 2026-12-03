"""Unit tests for the Lighthouse runner (no Node.js needed)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from auditors import lighthouse_runner  # noqa: E402


def test_missing_cli(monkeypatch) -> None:
    monkeypatch.setattr(lighthouse_runner.shutil, "which", lambda name: None)
    assert "not found" in lighthouse_runner.run_lighthouse("https://a.test/")["error"]


def test_runs_the_full_path_and_reads_utf8(monkeypatch) -> None:
    """On Windows, which() returns ...\\lighthouse.CMD; that full path must be what gets launched."""
    path = r"C:\Users\x\AppData\Roaming\npm\lighthouse.CMD"
    monkeypatch.setattr(lighthouse_runner.shutil, "which", lambda name: path)
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"], seen["kw"] = cmd, kw
        out = {"categories": {"accessibility": {"score": 0.9, "auditRefs": []}}, "audits": {}}
        return subprocess.CompletedProcess(cmd, 0, json.dumps(out), "")

    monkeypatch.setattr(lighthouse_runner.subprocess, "run", fake_run)
    result = lighthouse_runner.run_lighthouse("https://a.test/")
    assert seen["cmd"][0] == path
    assert seen["kw"]["encoding"] == "utf-8"
    assert result["scores"]["accessibility"] == 90
