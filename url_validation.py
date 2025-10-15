"""Utilities for validating and normalizing user supplied URLs."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse, urlunparse

ALLOWED_SCHEMES = ("http", "https")
DEFAULT_PORTS = {"http": 80, "https": 443}


class InvalidURLException(ValueError):
    """Raised when a provided URL fails validation."""


def _ensure_ip_is_allowed(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    if ip.is_private or ip.is_loopback or ip.is_link_local:
        raise InvalidURLException("URL resolves to a disallowed IP address")
    if ip.is_unspecified:
        raise InvalidURLException("URL resolves to an unspecified IP address")


def _resolve_hostname_ips(hostname: str) -> set[str]:
    try:
        addrinfo = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:  # pragma: no cover - error path asserted via exception
        raise InvalidURLException("Unable to resolve hostname") from exc

    ips: set[str] = set()
    for info in addrinfo:
        sockaddr = info[4]
        if not sockaddr:
            continue
        ip_str = sockaddr[0]
        if ip_str:
            ips.add(ip_str)
    if not ips:
        raise InvalidURLException("Unable to resolve hostname")
    return ips


def _format_netloc(hostname: str, port: int | None) -> str:
    host_lower = hostname.lower()
    try:
        ip_obj = ipaddress.ip_address(host_lower)
    except ValueError:
        # Domain names are IDNA encoded but urlparse already normalizes ASCII
        host_display = host_lower
    else:
        if isinstance(ip_obj, ipaddress.IPv6Address):
            host_display = f"[{host_lower}]"
        else:
            host_display = host_lower

    if port is not None:
        return f"{host_display}:{port}"
    return host_display


def validate_and_normalize_url(raw_url: str) -> str:
    """Validate, sanitize, and normalize a user supplied URL."""
    if raw_url is None or not raw_url.strip():
        raise InvalidURLException("URL is required")

    candidate = raw_url.strip()
    parsed = urlparse(candidate)
    if not parsed.scheme:
        parsed = urlparse(f"http://{candidate}")

    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise InvalidURLException("URL scheme must be http or https")

    if parsed.username or parsed.password:
        raise InvalidURLException("URL must not include username or password")

    hostname = parsed.hostname
    if not hostname:
        raise InvalidURLException("URL must include a valid hostname")

    try:
        hostname_ascii = hostname.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise InvalidURLException("URL hostname contains invalid characters") from exc

    try:
        port = parsed.port
    except ValueError as exc:
        raise InvalidURLException("URL port is invalid") from exc

    default_port = DEFAULT_PORTS[scheme]
    if port is not None and port != default_port:
        raise InvalidURLException("URL must use the default port for http/https")

    normalized_port = None if port == default_port else port

    # Validate IP addresses or resolve hostnames to IPs
    try:
        ip_obj = ipaddress.ip_address(hostname_ascii)
    except ValueError:
        ips = _resolve_hostname_ips(hostname_ascii)
        for ip_str in ips:
            _ensure_ip_is_allowed(ipaddress.ip_address(ip_str))
    else:
        _ensure_ip_is_allowed(ip_obj)

    netloc = _format_netloc(hostname_ascii, normalized_port)
    path = parsed.path or ""
    params = parsed.params or ""
    query = parsed.query or ""

    normalized = urlunparse((scheme, netloc, path, params, query, ""))
    return normalized
