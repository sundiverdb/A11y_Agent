"""Unit tests for the guard that keeps a shared agent off private networks."""

from __future__ import annotations

import http.server
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import netguard  # noqa: E402


@pytest.mark.parametrize("address", [
    "127.0.0.1", "10.0.0.5", "192.168.4.206", "172.16.0.1", "169.254.169.254", "0.0.0.0",
    "100.118.31.21", "224.0.0.1", "::1", "fe80::1%en0", "fd7a:115c:a1e0::1",
    "::ffff:192.168.1.1", "64:ff9b::c0a8:0101", "2002:c0a8:0101::1"])
def test_private_addresses(address: str) -> None:
    assert not netguard.is_public(address)


@pytest.mark.parametrize("address", ["93.184.215.14", "2606:2800:21f:cb07:6820:80da:af6b:8b2c"])
def test_public_addresses(address: str) -> None:
    assert netguard.is_public(address)


@pytest.mark.parametrize("url", [
    "http://127.0.0.1:5001/", "http://localhost/", "http://2130706433/", "http://[::1]/",
    "http://192.168.4.206:8081/"])
def test_check_urls_refuses_private_hosts(url: str) -> None:
    with pytest.raises(netguard.PrivateAddressError):
        netguard.check_urls(["https://does-not-exist.invalid/", url])


def test_one_private_answer_is_enough_to_refuse(monkeypatch: pytest.MonkeyPatch) -> None:
    answers = [(2, 1, 6, "", ("93.184.215.14", 80)), (2, 1, 6, "", ("10.0.0.1", 80))]
    monkeypatch.setattr(netguard.socket, "getaddrinfo", lambda *a, **k: answers)
    with pytest.raises(netguard.PrivateAddressError):
        netguard.resolve_public("mixed.example", 80)


@pytest.fixture()
def site():
    """A small local website: / answers "home", /away redirects to a private address."""
    class Site(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            away = self.path == "/away"
            self.send_response(302 if away else 200)
            if away:
                self.send_header("Location", "http://10.0.0.1/")
            self.end_headers()
            self.wfile.write(b"home " + self.path.encode())

        def log_message(self, *args) -> None:  # noqa: ANN002
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    netguard.turn_on()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    netguard.turn_off()
    httpd.shutdown()


def get(url: str) -> bytes:
    with netguard.open_url(urllib.request.Request(url), timeout=10, context=None) as resp:
        return resp.read()


def test_proxy_refuses_this_computer(site: str) -> None:
    with pytest.raises(urllib.error.HTTPError) as err:
        get(site)
    assert err.value.code == 502 and b"private network" in err.value.read()
    with pytest.raises(OSError):  # https goes through CONNECT
        get(site.replace("http:", "https:"))


def test_proxy_passes_public_sites_and_stops_redirects(
        site: str, monkeypatch: pytest.MonkeyPatch) -> None:
    real = netguard.is_public
    monkeypatch.setattr(netguard, "is_public", lambda a: a == "127.0.0.1" or real(a))
    assert get(f"{site}/a?b=1") == b"home /a?b=1"
    with pytest.raises(urllib.error.HTTPError) as err:
        get(f"{site}/away")
    assert err.value.code == 502


def test_guard_is_off_by_default() -> None:
    assert netguard.browser_options() == {} and netguard.chrome_flags() == ""
