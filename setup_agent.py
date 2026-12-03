#!/usr/bin/env python3
"""First-run setup for A11y Agent, run by the Start A11y Agent launchers.

Creates the .venv folder, installs the Python packages and the browser axe uses,
and makes an a11y_agent.env file for the WAVE key. It only does what is missing:
after the first run it takes a second, and it reinstalls packages on its own when
requirements.txt changes (for example after pulling an update).

Uses only the standard library, so it runs with the Python from python.org.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

MIN_PYTHON = (3, 11)
ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
MARKER = VENV / "a11y-setup.json"
REQUIREMENTS = ROOT / "requirements.txt"


def venv_python(venv_dir: Path = VENV) -> Path:
    """Path of the Python inside the virtual environment."""
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def requirements_hash(path: Path = REQUIREMENTS) -> str:
    """Fingerprint of requirements.txt, to notice when an update changes it."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_marker(path: Path = MARKER) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_marker(data: dict, path: Path = MARKER) -> None:
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def plan(marker: dict, venv_ok: bool, req_hash: str) -> list[str]:
    """Decide which setup steps are still needed."""
    steps = []
    if not venv_ok:
        steps.append("venv")
    if not venv_ok or marker.get("requirements") != req_hash:
        steps.append("packages")
    if not venv_ok or not marker.get("chromium"):
        steps.append("browser")
    return steps


def make_env_file(root: Path = ROOT) -> bool:
    """Create a11y_agent.env from the example, so the WAVE key has a place to go."""
    target, example = root / "a11y_agent.env", root / ".env.example"
    if target.exists() or not example.exists():
        return False
    shutil.copyfile(example, target)
    return True


def optional_tools() -> list[tuple[str, bool, str]]:
    """Report the optional extras: (name, ready, what to do if not)."""
    sys.path.insert(0, str(ROOT))
    env = ROOT / "a11y_agent.env"
    key = ""
    if env.exists():
        for line in env.read_text(encoding="utf-8", errors="replace").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "WAVE_API_KEY":
                key = value.strip()
    try:
        from auditors.pdf_runner import find_verapdf
        verapdf = bool(find_verapdf())
    except Exception:  # noqa: BLE001 - the report must never stop setup
        verapdf = False
    return [
        ("WAVE (paid key)", bool(key), "add your key to a11y_agent.env in the A11y_Agent folder"),
        ("Lighthouse", bool(shutil.which("lighthouse")),
         "install Google Chrome and Node.js, then run: npm install -g lighthouse"),
        ("PDF checks (veraPDF)", verapdf, "install Java (adoptium.net), then veraPDF (verapdf.org/software)"),
    ]


def print_report() -> None:
    print("A11y Agent is installed. axe checks are ready.\n")
    print("Optional extras:")
    for name, ready, todo in optional_tools():
        print(f"  {'Ready' if ready else 'Not set up':10}  {name}" + ("" if ready else f": {todo}"))
    print("\nYou can use the agent without the extras; just uncheck the tools you don't have.")
    print("The getting-started guide has the steps for each one.")


def _run(cmd: list[str], what: str) -> None:
    print(f"\n{what}…", flush=True)
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        print(f"\nSetup stopped before this step finished: {what} (error {result.returncode}).")
        print("Check your internet connection, then double-click the Start file again.")
        print("If it keeps failing, send the messages above to Dave.")
        sys.exit(1)


def main() -> int:
    if sys.version_info < MIN_PYTHON:
        print(f"This Python is {sys.version.split()[0]}; A11y Agent needs {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer.")
        print("Install the latest Python from https://www.python.org/downloads/ and try again.")
        return 2

    python = venv_python()
    marker = load_marker()
    steps = plan(marker, python.exists(), requirements_hash())
    if make_env_file():
        print("Made a11y_agent.env. Add your WAVE key there if you have one (optional).")
    if not steps:
        return 0

    print("Setting up A11y Agent. The first time takes a few minutes; please keep this window open.")
    if "venv" in steps:
        print("\nCreating a private Python folder (.venv)…", flush=True)
        venv.create(VENV, with_pip=True, clear=VENV.exists())
        marker = {}
    if "packages" in steps:
        _run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(REQUIREMENTS)],
             "Installing the agent's Python packages")
        marker["requirements"] = requirements_hash()
        save_marker(marker)
    if "browser" in steps:
        _run([str(python), "-m", "playwright", "install", "chromium"],
             "Downloading the browser axe uses (about 150 MB)")
        marker["chromium"] = True
        save_marker(marker)
    print("\nSetup is done.\n", flush=True)
    return 0


if __name__ == "__main__":
    code = main()
    if code == 0 and "--report" in sys.argv:
        print_report()
    sys.exit(code)
