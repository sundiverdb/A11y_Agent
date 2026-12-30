"""Keep the shared agent away from private networks.

People who use a shared agent choose which addresses it opens. Without a guard, they could
make it open devices on the owner's home network, or services on the Mac itself. When the
guard is on, the browser, Lighthouse and the agent's own downloads all go through a small
proxy on this computer that connects only to public internet addresses. Because the proxy
looks up each name itself and connects to the address it checked, redirects, scripts on a
page and names that change their address are covered too.
"""

from __future__ import annotations

import ipaddress
import select
import socket
import socketserver
import ssl
import threading
import urllib.request
from typing import Any
from urllib.parse import urlsplit

CONNECT_TIMEOUT = 15
IDLE_TIMEOUT = 120
MAX_HEADER_BYTES = 65_536
_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_proxy: "GuardProxy | None" = None


class PrivateAddressError(ValueError):
    """The address leads to a private network."""


def is_public(address: str) -> bool:
    """True for an IP address on the public internet (not home, Tailscale or this computer)."""
    ip = ipaddress.ip_address(address.split("%", 1)[0])
    if isinstance(ip, ipaddress.IPv6Address):
        inner = ip.ipv4_mapped or ip.sixtofour
        if inner is None and ip in _NAT64:
            inner = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
        if inner is not None:
            return is_public(str(inner))
    return ip.is_global and not ip.is_multicast


def resolve_public(host: str, port: int) -> list[str]:
    """Look a host up. Raises PrivateAddressError if any of its addresses is private."""
    found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    addresses = list(dict.fromkeys(str(item[4][0]) for item in found))
    if not all(is_public(a) for a in addresses):
        raise PrivateAddressError(
            f"{host} is on a private network. The shared agent only checks public websites.")
    return addresses


def check_urls(urls: list[str]) -> None:
    """Refuse web addresses that lead to a private network, before any tool opens them."""
    for host in dict.fromkeys(urlsplit(u).hostname or "" for u in urls):
        try:
            resolve_public(host, 443)
        except (OSError, UnicodeError):
            continue  # it doesn't exist; the tools report that themselves


class _GuardHandler(socketserver.BaseRequestHandler):
    """Serve one proxied connection: CONNECT for https, a plain request for http."""

    def handle(self) -> None:
        """Read the request's headers, check its target, then pass bytes both ways."""
        self.request.settimeout(CONNECT_TIMEOUT)
        data = b""
        try:
            while b"\r\n\r\n" not in data:
                chunk = self.request.recv(8192)
                if not chunk or len(data) > MAX_HEADER_BYTES:
                    return
                data += chunk
            head, rest = data.split(b"\r\n\r\n", 1)
            lines = head.decode("latin-1").split("\r\n")
            method, target, version = lines[0].split(" ", 2)
            parts = urlsplit(f"//{target}" if method == "CONNECT" else target)
            host, port = parts.hostname, parts.port or (443 if method == "CONNECT" else 80)
            if not host or (method != "CONNECT" and parts.scheme != "http"):
                self._refuse(400, "Bad request")
                return
            upstream = self._connect(host, port)
        except (OSError, ValueError) as exc:
            self._refuse(502, str(exc))
            return
        with upstream:
            try:
                if method == "CONNECT":
                    self.request.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
                    first = rest
                else:
                    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
                    keep = [line for line in lines[1:] if line.split(":", 1)[0].strip().lower()
                            not in ("connection", "proxy-connection", "proxy-authorization")]
                    request = [f"{method} {path} {version}", *keep, "Connection: close", "", ""]
                    first = "\r\n".join(request).encode("latin-1") + rest
                if first:
                    upstream.sendall(first)
                self._relay(upstream)
            except OSError:
                pass  # either side hung up

    @staticmethod
    def _connect(host: str, port: int) -> socket.socket:
        error: OSError | None = None
        for address in resolve_public(host, port):
            try:
                return socket.create_connection((address, port), timeout=CONNECT_TIMEOUT)
            except OSError as exc:
                error = exc
        raise error or OSError(f"Couldn't connect to {host}.")

    def _refuse(self, code: int, reason: str) -> None:
        body = reason.encode("utf-8", "replace")
        head = (f"HTTP/1.1 {code} Refused\r\nContent-Type: text/plain; charset=utf-8\r\n"
                f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n")
        try:
            self.request.sendall(head.encode() + body)
        except OSError:
            pass

    def _relay(self, upstream: socket.socket) -> None:
        client = self.request
        client.settimeout(IDLE_TIMEOUT)
        upstream.settimeout(IDLE_TIMEOUT)
        other = {client: upstream, upstream: client}
        open_ends = [client, upstream]
        while open_ends:
            ready, _, _ = select.select(open_ends, [], [], IDLE_TIMEOUT)
            if not ready:
                return
            for source in ready:
                data = source.recv(65_536)
                if data:
                    other[source].sendall(data)
                    continue
                open_ends.remove(source)
                if source is upstream:
                    return
                upstream.shutdown(socket.SHUT_WR)


class GuardProxy(socketserver.ThreadingTCPServer):
    """The filtering proxy. It listens on this computer only."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(self) -> None:
        """Listen on a free local port and serve in the background."""
        super().__init__(("127.0.0.1", 0), _GuardHandler)
        threading.Thread(target=self.serve_forever, daemon=True).start()

    @property
    def url(self) -> str:
        """The proxy's address, as browsers and urllib expect it."""
        return f"http://127.0.0.1:{self.server_address[1]}"


def turn_on() -> str:
    """Start the guard for this process and return the proxy's address."""
    global _proxy
    if _proxy is None:
        _proxy = GuardProxy()
    return _proxy.url


def turn_off() -> None:
    """Stop the guard (used by tests)."""
    global _proxy
    if _proxy is not None:
        _proxy.shutdown()
        _proxy.server_close()
        _proxy = None


def browser_options() -> dict[str, Any]:
    """Extra Playwright launch options. Empty when the guard is off."""
    if _proxy is None:
        return {}
    return {"proxy": {"server": _proxy.url, "bypass": "<-loopback>"},
            "args": ["--force-webrtc-ip-handling-policy=disable_non_proxied_udp"]}


def chrome_flags() -> str:
    """Extra Chrome flags for the Lighthouse command. Empty when the guard is off."""
    if _proxy is None:
        return ""
    return (f" --proxy-server={_proxy.url} --proxy-bypass-list=<-loopback>"
            " --force-webrtc-ip-handling-policy=disable_non_proxied_udp")


class _AlwaysProxy(urllib.request.ProxyHandler):
    """Send every request to the guard.

    urllib's own handler skips the proxy for addresses in no_proxy, or in the Mac's proxy
    exceptions, which often list the local network.
    """

    def proxy_open(self, req: urllib.request.Request, proxy: str, type: str) -> None:  # noqa: A002
        """Point the request at the guard, whatever its address."""
        req.set_proxy(urlsplit(proxy).netloc, "http")


def open_url(request: urllib.request.Request, timeout: float,
             context: ssl.SSLContext | None) -> Any:
    """urlopen, through the guard when it is on."""
    if _proxy is None:
        return urllib.request.urlopen(request, timeout=timeout, context=context)
    opener = urllib.request.build_opener(
        _AlwaysProxy({"http": _proxy.url, "https": _proxy.url}),
        urllib.request.HTTPSHandler(context=context))
    return opener.open(request, timeout=timeout)
