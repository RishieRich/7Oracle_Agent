"""The only way out to the web. Feeds supply the links, so an attacker can too: every address is checked
before it is opened, and a reply has a size limit."""

from ipaddress import ip_address
from socket import getaddrinfo

import httpx

HEADERS = {"User-Agent": "frontier-brief/1.0"}
MAX_BYTES = 10_000_000


class Refused(httpx.RequestError):
    """We chose not to open this. Callers treat it like any other network trouble."""


def refuse_internal(request: httpx.Request) -> None:
    """Runs before every request, so a redirect to an internal address is caught as well."""
    try:
        found = getaddrinfo(request.url.host, None)
    except OSError:
        return  # no such name: the request fails by itself, or a proxy looks the name up
    for *_, address in found:
        ip = ip_address(address[0].split("%")[0])
        if ip.is_multicast or not ip.is_global:
            raise Refused(f"{request.url.host} is an internal address")


def download(url: str) -> bytes:
    """The body of a page or feed. Raises httpx.HTTPError or httpx.InvalidURL when there is none."""
    options = {"timeout": 25, "follow_redirects": True, "max_redirects": 5, "headers": HEADERS}
    hooks = {"request": [refuse_internal]}
    with httpx.Client(event_hooks=hooks, **options) as client, client.stream("GET", url) as response:
        response.raise_for_status()
        body = bytearray()
        for chunk in response.iter_bytes():
            body += chunk
            if len(body) > MAX_BYTES:
                raise Refused(f"{url} is too large")
    return bytes(body)
