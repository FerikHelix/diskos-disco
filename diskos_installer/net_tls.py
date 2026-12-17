# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""HTTPS URL policy and TLS context for official FiiO firmware downloads.

Only the exact FiiO firmware hosts are accepted, only over HTTPS on the default
port, and without userinfo. The TLS context always verifies certificates and
hostnames. No new CA package is required: system trust roots are used, plus
certifi's bundle when it happens to be installed.
"""

import os
import re
import ssl
from urllib.parse import urlsplit

from . import errors

ALLOWED_HOSTS = frozenset({
    "fiio-firmware.fiio.net",
    "fiio-firmware.oss-us-west-1.aliyuncs.com",
})

# Deliberately strict: no userinfo, percent-escapes, whitespace, backslashes,
# non-ASCII, alternate ports or trailing dots can slip past this pattern.
_URL_RE = re.compile(r"^https://([A-Za-z0-9.-]+)(?::443)?(?:[/?][^\s]*)?$", re.IGNORECASE)


class UrlNotAllowed(errors.DiskOSError):
    code = "E166"


def check_url(url):
    """Return `url` unchanged when it is an allowed FiiO firmware HTTPS URL.

    Raises UrlNotAllowed for anything else. The returned value is not rewritten
    or normalised, so callers keep using the exact pinned/redirect URL.
    """
    if not isinstance(url, str) or not url:
        raise UrlNotAllowed("invalid firmware URL")
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in url):
        raise UrlNotAllowed("firmware URL contains control characters")
    if "\\" in url or "%" in url:
        raise UrlNotAllowed("firmware URL contains unsafe characters")
    match = _URL_RE.fullmatch(url)
    if not match:
        raise UrlNotAllowed("firmware URL must be HTTPS on port 443")
    host = match.group(1)
    if host.endswith(".") or host.lower() not in ALLOWED_HOSTS:
        raise UrlNotAllowed(f"firmware host is not allowed: {host}")
    try:
        parts = urlsplit(url)
        if parts.scheme.lower() != "https":
            raise ValueError("scheme")
        if parts.username is not None or parts.password is not None:
            raise ValueError("userinfo")
        if parts.port not in (None, 443):
            raise ValueError("port")
        if (parts.hostname or "").lower() not in ALLOWED_HOSTS:
            raise ValueError("host")
    except ValueError as exc:
        raise UrlNotAllowed("firmware URL is not allowed") from exc
    return url


def build_context(bundle=None, environ=None):
    """Build the verifying TLS context used for firmware downloads.

    `bundle` is an optional extra CA file (used by tests and custom trust setups).
    `environ` defaults to os.environ; a non-empty SSL_CERT_FILE is loaded as an
    extra root file. Invalid explicit bundles raise PreflightError (E150).
    """
    ctx = ssl.create_default_context(purpose=ssl.Purpose.SERVER_AUTH)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.check_hostname = True

    # Optional certifi bundle when available (helps frozen/macOS builds).
    try:
        import certifi  # type: ignore
        ca = certifi.where()
        if ca and os.path.isfile(ca):
            ctx.load_verify_locations(cafile=ca)
    except Exception:
        pass

    env = os.environ if environ is None else environ
    custom = env.get("SSL_CERT_FILE") if hasattr(env, "get") else None
    for path in (custom, bundle):
        if not path:
            continue
        if not os.path.isfile(path):
            raise errors.PreflightError(
                f"TLS CA file not found: {path}", code="E150",
                action="unset SSL_CERT_FILE or point it at a readable PEM CA bundle")
        try:
            ctx.load_verify_locations(cafile=path)
        except (OSError, ssl.SSLError) as exc:
            raise errors.PreflightError(
                f"could not load TLS CA file {path}: {exc}", code="E150",
                action="use a valid PEM certificate bundle, or unset SSL_CERT_FILE") from exc
    return ctx
