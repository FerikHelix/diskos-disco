# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""Streaming download of one pinned FiiO firmware ZIP into the verified cache.

Bytes go directly into a cache-owned `.part` file in bounded chunks. The length
is checked while receiving (never reading more than the pinned size plus one
byte), then the partial is re-hashed and atomically promoted by the catalogue.
Any failure or cancellation removes the partial; a retry always restarts from
byte zero (no Range/resume state).

Redirect policy is applied to every hop before it is followed: HTTPS port 443,
an exact allowlisted host, and no userinfo. Relative Location values are
resolved against the current URL. Only HTTP 200 carries a body.
"""

import contextlib
import errno
import http.client
import os
import socket
import ssl
import time
import urllib.error
import urllib.request
from urllib.parse import urljoin

from . import errors, firmware_catalogue, net_tls

MAX_HOPS = 5
CHUNK = 1 << 18
_PROGRESS_STEP = 1 << 16
_open = open  # seam for disk-full tests


class DownloadError(errors.DiskOSError):
    code = "E160"


class NetworkError(DownloadError):
    code = "E161"


class Timeout(NetworkError):
    code = "E162"


class DeadlineExceeded(NetworkError):
    code = "E163"


class TlsError(DownloadError):
    code = "E164"


class HttpStatusError(DownloadError):
    code = "E165"

    def __init__(self, status, message=None, action=None):
        self.status = status
        super().__init__(
            message or f"FiiO answered HTTP {status}",
            action=action or "try again later, or download the ZIP in a browser",
        )


class RedirectRefused(DownloadError):
    code = "E166"


class SizeMismatch(DownloadError):
    code = "E167"


class HashMismatch(DownloadError):
    code = "E168"


class DiskFull(DownloadError):
    code = "E169"


class Cancelled(DownloadError):
    code = "E170"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Stop urllib following redirects so our own per-hop policy applies."""

    def http_error_302(self, req, fp, code, msg, headers):
        return None

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


def _classify(exc):
    reason = exc.reason if isinstance(exc, urllib.error.URLError) else exc
    if isinstance(reason, ssl.SSLError):
        return TlsError(
            f"Could not verify FiiO's secure connection ({reason})",
            action="check this computer's date, or use the browser download",
        )
    if isinstance(reason, (socket.timeout, TimeoutError)):
        return Timeout("The connection timed out", action="check the connection and retry")
    if isinstance(reason, http.client.IncompleteRead):
        return SizeMismatch("The download ended early", action="check the connection and retry")
    return NetworkError(f"Network error: {reason}", action="check the connection and retry")


def _write_error(exc):
    if exc.errno in (errno.ENOSPC, getattr(errno, "EDQUOT", errno.ENOSPC)):
        return DiskFull(
            "Not enough space to save the firmware",
            action="free some disk space and retry",
        )
    return DownloadError(f"Cannot write the firmware download: {exc}",
                         action="check free space and folder permissions and retry")


@contextlib.contextmanager
def _writing(stream):
    try:
        with stream:
            yield stream
    except OSError as exc:
        raise _write_error(exc) from exc


def download(version, run_lock=None, progress=None, cancel=None, context=None,
             timeout=15.0, deadline=1800.0, clock=time.monotonic):
    """Download, verify and cache the pinned ZIP for `version`; return its path.

    progress(done, total) reports monotonic byte counts against the pinned size,
    ending at total. cancel() returns true to stop. Raises a DownloadError
    subclass; no partial file is left behind on failure.
    """
    pin = firmware_catalogue._pin(version)
    started = clock()

    def check():
        if cancel is not None and cancel():
            raise Cancelled("Firmware download cancelled")
        if clock() - started > deadline:
            raise DeadlineExceeded(
                "The download took too long",
                action="retry, or use the browser download",
            )

    check()
    try:
        url = net_tls.check_url(pin.url)
    except net_tls.UrlNotAllowed as exc:
        raise RedirectRefused(f"Catalogue URL is not allowed: {exc.message}") from exc
    ctx = context if context is not None else net_tls.build_context()
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx), _NoRedirect())
    response = None
    for _hop in range(MAX_HOPS + 1):
        check()
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "diskos-installer", "Accept-Encoding": "identity"},
        )
        remaining = max(0.001, min(timeout, deadline - (clock() - started)))
        try:
            response = opener.open(request, timeout=remaining)
            break
        except urllib.error.HTTPError as exc:
            status, location = exc.code, exc.headers.get("Location")
            exc.close()
            if status not in (301, 302, 303, 307, 308):
                raise HttpStatusError(status) from None
            if not location:
                raise RedirectRefused("Redirect without a target") from None
            try:
                url = net_tls.check_url(urljoin(url, location))
            except (ValueError, net_tls.UrlNotAllowed) as bad:
                raise RedirectRefused(f"Redirect refused: {bad}") from None
        except (urllib.error.URLError, OSError, http.client.HTTPException) as exc:
            raise _classify(exc) from exc
    else:
        raise RedirectRefused("Too many redirects")

    total = pin.size
    done = reported = 0
    partial = None
    published = False
    try:
        with response:
            if response.status != 200:
                raise HttpStatusError(response.status)
            length = response.headers.get("Content-Length")
            if length is not None and length.strip() != str(total):
                raise SizeMismatch(f"FiiO reports {length} bytes, expected {total}")
            try:
                partial = firmware_catalogue.new_partial(version, run_lock)
                out = _open(partial, "wb")
            except OSError as exc:
                raise _write_error(exc) from exc
            with _writing(out):
                if progress:
                    progress(0, total)
                while True:
                    check()
                    try:
                        chunk = response.read1(min(CHUNK, total + 1 - done))
                    except (OSError, http.client.HTTPException) as exc:
                        raise _classify(exc) from exc
                    if not chunk:
                        break
                    done += len(chunk)
                    if done > total:
                        raise SizeMismatch(f"More data than the pinned {total} bytes")
                    try:
                        out.write(chunk)
                    except OSError as exc:
                        raise _write_error(exc) from exc
                    if progress and (done - reported >= _PROGRESS_STEP or done == total):
                        reported = done
                        progress(done, total)
                out.flush()
                os.fsync(out.fileno())
            if done != total:
                raise SizeMismatch(f"The download ended early ({done} of {total} bytes)")
            try:
                path = firmware_catalogue.promote(partial, version, run_lock, check=check)
            except ValueError as exc:
                raise HashMismatch(
                    f"The download does not match the verified FiiO {version} file",
                ) from exc
            except OSError as exc:
                raise _write_error(exc) from exc
            published = True
            return path
    finally:
        if partial and not published:
            try:
                os.unlink(partial)
            except OSError:
                pass
