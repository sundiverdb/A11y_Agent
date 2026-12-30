#!/usr/bin/env python3
"""Keep the shared agent running on a Mac: start it at login, and again if it stops.

Usage:
    .venv/bin/python shared_service.py install     start it now and at every login
    .venv/bin/python shared_service.py restart     load new code after a git pull
    .venv/bin/python shared_service.py status
    .venv/bin/python shared_service.py uninstall
"""

from __future__ import annotations

import os
import plistlib
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import shared_access

ROOT = Path(__file__).resolve().parent
LABEL = "net.usablepatterns.a11y-agent"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
LOG = Path.home() / "Library" / "Logs" / "A11yAgent.log"
HEALTH = "http://127.0.0.1:5001/health"


def job() -> dict[str, Any]:
    """The launchd settings for the shared agent."""
    return {
        "Label": LABEL,
        "ProgramArguments": [str(ROOT / ".venv" / "bin" / "python"),
                             str(ROOT / "audit_server.py"), "--shared"],
        "WorkingDirectory": str(ROOT),
        # launchd's own PATH leaves out the folder where Node.js puts Lighthouse.
        "EnvironmentVariables": {
            "PATH": "/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"},
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 30,
        "StandardOutPath": str(LOG),
        "StandardErrorPath": str(LOG),
    }


def _launchctl(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def _health() -> str:
    """"shared", "local" (started by double-click) or "" when nothing answers."""
    try:
        with urllib.request.urlopen(HEALTH, timeout=2) as resp:
            return "shared" if b'"shared": true' in resp.read() else "local"
    except (urllib.error.URLError, OSError):
        return ""


def _wait_until_up() -> int:
    for _ in range(20):
        if _health() == "shared":
            print("The shared agent is running.")
            return 0
        time.sleep(0.5)
    print(f"The shared agent didn't start. Its messages are in {LOG}")
    return 1


def main(argv: list[str]) -> int:
    """Run one command and return the exit code."""
    command = argv[0] if argv else ""
    target = f"gui/{os.getuid()}" if hasattr(os, "getuid") else ""
    if command not in ("install", "restart", "status", "uninstall"):
        print(__doc__)
        return 2
    if sys.platform != "darwin":
        print("This command works on a Mac only.")
        return 2
    if command == "status":
        state = _health()
        print({"shared": "The shared agent is running.",
               "local": "The agent is running, but only for this computer.",
               "": "The agent isn't running."}[state])
        return 0 if state == "shared" else 1
    if command == "uninstall":
        _launchctl("bootout", f"{target}/{LABEL}")
        PLIST.unlink(missing_ok=True)
        print("The shared agent is stopped and won't start again. Results are kept.")
        return 0
    if command == "restart":
        result = _launchctl("kickstart", "-k", f"{target}/{LABEL}")
        if result.returncode:
            print("The shared agent isn't installed yet. Use: shared_service.py install")
            return 1
        time.sleep(1)
        return _wait_until_up()
    if not Path(job()["ProgramArguments"][0]).exists():
        print("Run setup_agent.py first. It installs what the agent needs.")
        return 1
    if not shared_access.allowed_logins():
        print("Add A11Y_SHARED_USERS to a11y_agent.env first. See .env.example.")
        return 1
    _launchctl("bootout", f"{target}/{LABEL}")
    time.sleep(1)
    if _health() == "local":
        print("The agent is already open in another window. Close that window, then try again.")
        return 1
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_bytes(plistlib.dumps(job()))
    result = _launchctl("bootstrap", target, str(PLIST))
    if result.returncode:
        print(f"macOS didn't accept the service: {result.stderr.strip()}")
        return 1
    return _wait_until_up()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
