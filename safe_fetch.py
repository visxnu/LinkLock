"""Fetch a visitor's link without letting it reach private machines."""
import ipaddress
import socket
import time
from urllib.parse import urljoin, urlparse

import requests

MAX_BYTES = 1_000_000
MAX_REDIRECTS = 5
MAX_SECONDS = 10


def is_public_host(host):
    """True only if every address behind the host is on the public internet."""
    try:
        infos = socket.getaddrinfo(host, None)
        return bool(infos) and all(
            ipaddress.ip_address(i[4][0].split("%")[0]).is_global for i in infos
        )
    except (OSError, ValueError, UnicodeError):
        return False


def safe_get(url):
    """Like requests.get, but checks every redirect and limits size and time."""
    history = []
    deadline = time.monotonic() + MAX_SECONDS
    for _ in range(MAX_REDIRECTS + 1):
        parts = urlparse(url)
        if parts.scheme not in ("http", "https") or not is_public_host(parts.hostname):
            raise ValueError("This address can't be opened")
        response = requests.get(url, timeout=5, allow_redirects=False, stream=True)
        if response.is_redirect:
            response.close()
            history.append(response)
            url = urljoin(url, response.headers["location"])
            continue
        body = b""
        for chunk in response.iter_content(16384):
            body += chunk
            if len(body) >= MAX_BYTES or time.monotonic() > deadline:
                break
        response.close()
        response._content = body[:MAX_BYTES]
        response.history = history
        return response
    raise ValueError("Too many redirects")
