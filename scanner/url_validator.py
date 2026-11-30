"""Public-URL validation used before navigation and for browser requests."""

import ipaddress
import socket
from urllib.parse import urlparse

_BLOCKED_SUFFIXES = (".localhost", ".local", ".internal", ".test", ".invalid")


def is_safe_url(url):
    try:
        if not isinstance(url, str) or not url.strip() or len(url) > 2048:
            return False
        parsed = urlparse(url.strip())
        if parsed.scheme.lower() not in ("http", "https"):
            return False
        if not parsed.hostname or parsed.username or parsed.password:
            return False
        # Force validation of malformed ports.
        if parsed.port is not None and not (1 <= parsed.port <= 65535):
            return False

        hostname = parsed.hostname.rstrip(".").lower()
        if hostname == "localhost" or hostname.endswith(_BLOCKED_SUFFIXES):
            return False

        try:
            direct_ip = ipaddress.ip_address(hostname)
            return direct_ip.is_global
        except ValueError:
            pass

        answers = socket.getaddrinfo(
            hostname,
            parsed.port or (443 if parsed.scheme.lower() == "https" else 80),
            type=socket.SOCK_STREAM,
        )
        if not answers:
            return False

        resolved = set()
        for answer in answers:
            address = ipaddress.ip_address(answer[4][0].split("%", 1)[0])
            resolved.add(address)

        # Reject the hostname if even one DNS answer is non-public.
        return bool(resolved) and all(address.is_global for address in resolved)
    except (ValueError, OSError, socket.gaierror):
        return False
