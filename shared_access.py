"""Who may use the shared agent, and where each person's results are kept.

The shared agent sits behind Tailscale Serve, which adds the signed-in person's login to each
request and removes any copy a visitor sends. The agent still listens on this computer only,
so nobody on the network can reach it without going through Tailscale.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from email.header import decode_header, make_header
from email.message import Message
from pathlib import Path
from urllib.parse import urlsplit

from auditors.asqatasun_runner import _load_env_file

ENV_FILE = Path(__file__).resolve().parent / "a11y_agent.env"
LOGIN_HEADER = "Tailscale-User-Login"


class AccessDenied(Exception):
    """This request may not use the shared agent."""


@dataclass(frozen=True)
class Person:
    """Someone who may use the shared agent."""

    login: str
    wave: bool

    @property
    def folder(self) -> Path:
        """This person's own results folder."""
        slug = re.sub(r"[^a-z0-9]+", "-", self.login).strip("-")[:40] or "person"
        digest = hashlib.sha256(self.login.encode()).hexdigest()[:8]
        root = os.environ.get("A11Y_AGENT_SHARED", Path.home() / ".a11y_agent" / "shared")
        return Path(root) / f"{slug}-{digest}" / "runs"


def _logins(name: str) -> set[str]:
    value = _load_env_file(ENV_FILE).get(name) or os.environ.get(name, "")
    return {part.strip().lower() for part in value.split(",") if part.strip()}


def allowed_logins() -> set[str]:
    """Logins listed in A11Y_SHARED_USERS. Read each time, so edits need no restart."""
    return _logins("A11Y_SHARED_USERS")


def identify(headers: Message) -> Person:
    """Return the person behind a request, or raise AccessDenied with what to do."""
    host = (headers.get("Host") or "").lower()
    if not (urlsplit(f"//{host}").hostname or "").endswith(".ts.net"):
        raise AccessDenied("This agent is shared through Tailscale. Open its https address, "
                           "which ends in .ts.net.")
    origin = headers.get("Origin")
    if origin is not None and origin.lower() != f"https://{host}":
        raise AccessDenied("Requests from this website are not allowed.")
    login = str(make_header(decode_header(headers.get(LOGIN_HEADER) or ""))).strip().lower()
    if not login:
        raise AccessDenied("Tailscale didn't say who you are. Sign in to Tailscale as a person, "
                           "then try again.")
    if login not in allowed_logins():
        raise AccessDenied(f"{login} isn't on this agent's list of people. Ask its owner to add "
                           "you.")
    return Person(login, login in _logins("A11Y_SHARED_WAVE_USERS"))
