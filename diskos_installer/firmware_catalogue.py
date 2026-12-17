# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""Pinned official FiiO firmware ZIP catalogue and verified cache.

The whole-ZIP pins are the trust anchor for automatic download: a candidate is
only ever handed to image extraction after its exact size and SHA-256 match an
entry here. Cache files are re-hashed on every reuse, and corrupt owned entries
are deleted. Local user-selected files are never moved or deleted.
"""

import hashlib
import os
import re
import tempfile
from types import MappingProxyType
from typing import NamedTuple

from . import basegate, imagebuild, state


class Firmware(NamedTuple):
    url: str
    size: int
    sha256: str
    name: str


CATALOGUE = MappingProxyType({
    "209": Firmware(
        "https://fiio-firmware.oss-us-west-1.aliyuncs.com/DISC/"
        "SNOWSKY_DISC_update_20260603_v209.zip",
        98605727,
        "aebd9a2cbb11d7690a79291e7b7534cba6f3194e1411167641b38d26562d9bfd",
        "FiiO V2.09",
    ),
    "228": Firmware(
        "https://fiio-firmware.fiio.net/DISC/SNOWSKY_DISC_update_20260724_v228.zip",
        112808122,
        "90e7644465b40840d501acd1dd933b5b1d0cef679576457cdc000f0cdfa7d25b",
        "FiiO V2.28",
    ),
    "240": Firmware(
        "https://fiio-firmware.fiio.net/DISC/SNOWSKY_DISC_update_20260820_v240.zip",
        128281609,
        "2eaa605858b1ed9b9fdb930d5352f87acaf1197cea1317bc520fb48a0ded10cb",
        "FiiO V2.40",
    ),
    "257": Firmware(
        "https://fiio-firmware.fiio.net/DISC/SNOWSKY_DISC_update_20260909_v257.zip",
        105680009,
        "2bfad000609440bcbf492468e9e5f8f3d5e0bade797323431a15b5755688bfcf",
        "FiiO V2.57",
    ),
})
DEFAULT_VERSION = "257"

_SAFE_ZIP_NAME = re.compile(r"[A-Za-z0-9._-]+\.zip")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


def check_consistency():
    """Fail when the catalogue disagrees with the installer's supported set.

    The supported set is the intersection of INSTALL_FW, PINNED_ROOTFS and the
    known firmware bases. Any extra or missing catalogue version is drift and
    must not silently ship.
    """
    supported = (set(imagebuild.INSTALL_FW) & set(imagebuild.PINNED_ROOTFS)
                 & set(basegate.CATALOGUE))
    if set(CATALOGUE) != supported:
        raise RuntimeError(
            "firmware catalogue version drift: ZIP=%s, supported=%s"
            % (sorted(CATALOGUE), sorted(supported)))
    for version, pin in CATALOGUE.items():
        if (not isinstance(pin, Firmware) or not pin.url.startswith("https://")
                or not isinstance(pin.size, int) or pin.size <= 0
                or not isinstance(pin.sha256, str) or not _SHA256_RE.fullmatch(pin.sha256)
                or not isinstance(pin.name, str) or not pin.name.strip()):
            raise RuntimeError(f"invalid firmware catalogue entry for {version!r}")
    return True


check_consistency()


def _pin(version):
    check_consistency()
    try:
        return CATALOGUE[version]
    except KeyError:
        raise ValueError(f"no supported firmware version {version!r}") from None


def _cache_name(pin):
    name = pin.url.rsplit("/", 1)[-1]
    if (not _SAFE_ZIP_NAME.fullmatch(name) or name.startswith(".")
            or ".." in name or "/" in name or "\\" in name):
        raise ValueError("unsafe firmware filename in catalogue URL")
    return name


def cache_dir():
    directory = os.path.join(state.state_dir(), "firmware")
    os.makedirs(directory, exist_ok=True)
    return directory


def _cache_path(pin):
    return os.path.join(cache_dir(), _cache_name(pin))


def _verify_stream(stream, pin, output=None, check=None):
    """Read at most pin.size + 1 bytes, hashing as we go; raise ValueError on mismatch."""
    digest = hashlib.sha256()
    length = 0
    while True:
        if check is not None:
            check()
        chunk = stream.read(min(1 << 20, pin.size + 1 - length))
        if not chunk:
            break
        length += len(chunk)
        if length > pin.size:
            raise ValueError("firmware ZIP exceeds pinned size")
        digest.update(chunk)
        if output is not None:
            output.write(chunk)
    if length != pin.size or digest.hexdigest() != pin.sha256:
        raise ValueError("firmware ZIP does not match pinned size and SHA-256")
    return length, digest.hexdigest()


def verify(path, version):
    """Verify a file against the whole-ZIP pin before any ZIP parsing."""
    pin = _pin(version)
    with open(path, "rb") as stream:
        _verify_stream(stream, pin)


def cached(version, run_lock=None):
    """Return a re-hashed cache path, or None.

    A cache entry that fails verification is an owned corrupt file and is
    removed before returning None. `run_lock` is accepted for callers that hold
    the installer's run lock; filesystem locking is enforced by the caller.
    """
    pin = _pin(version)
    path = _cache_path(pin)
    try:
        with open(path, "rb") as stream:
            _verify_stream(stream, pin)
    except FileNotFoundError:
        return None
    except ValueError:
        try:
            os.unlink(path)
            state._fsync_dir(os.path.dirname(path))
            state._fsync_dir(state.state_dir())
        except OSError:
            pass
        return None
    except OSError:
        return None
    return path


def new_partial(version, run_lock=None):
    """Create a unique, empty cache-owned `.part` file and return its path."""
    pin = _pin(version)
    directory = cache_dir()
    base = _cache_name(pin)
    fd, path = tempfile.mkstemp(prefix=base + ".", suffix=".part", dir=directory)
    os.close(fd)
    return path


def _check_owned_partial(partial, path):
    if not isinstance(partial, str) or not partial.endswith(".part"):
        raise ValueError("not a cache-owned partial download")
    if os.path.abspath(os.path.dirname(partial)) != os.path.abspath(os.path.dirname(path)):
        raise ValueError("not a cache-owned partial download")
    try:
        st = os.lstat(partial)
    except OSError as exc:
        raise ValueError("not a cache-owned partial download") from exc
    import stat as _stat
    if not _stat.S_ISREG(st.st_mode):
        raise ValueError("not a cache-owned partial download")


def promote(partial, version, run_lock=None, check=None):
    """Flush, verify and atomically publish a cache-owned `.part` file."""
    pin = _pin(version)
    path = _cache_path(pin)
    _check_owned_partial(partial, path)
    with open(partial, "rb+") as stream:
        os.fsync(stream.fileno())
    with open(partial, "rb") as stream:
        _verify_stream(stream, pin, check=check)
    if check is not None:
        check()
    os.replace(partial, path)
    state._fsync_dir(os.path.dirname(path))
    state._fsync_dir(state.state_dir())
    return path


def store(source, version, run_lock=None):
    """Copy and verify local bytes into the cache; originals are untouched."""
    pin = _pin(version)
    path = _cache_path(pin)
    directory = os.path.dirname(path)
    fd, partial = tempfile.mkstemp(prefix=os.path.basename(path) + ".", suffix=".part",
                                   dir=directory)
    try:
        with os.fdopen(fd, "wb") as output:
            with open(source, "rb") as stream:
                _verify_stream(stream, pin, output=output)
            output.flush()
            os.fsync(output.fileno())
        return promote(partial, version, run_lock)
    finally:
        if os.path.exists(partial):
            try:
                os.unlink(partial)
            except OSError:
                pass


def cleanup_owned(version=None):
    """Remove owned `.part` leftovers in the firmware cache.

    Only cache-owned `.part` regular files are touched; final cache entries are
    re-verified by `cached()` and never deleted here. Returns removed paths.
    """
    directory = os.path.join(state._state_base(), "firmware")
    if not os.path.isdir(directory):
        return []
    prefixes = []
    pins = [CATALOGUE[version]] if version in CATALOGUE else list(CATALOGUE.values())
    if version is None:
        pins = list(CATALOGUE.values())
    for pin in pins:
        try:
            prefixes.append(_cache_name(pin) + ".")
        except ValueError:
            pass
    removed = []
    for name in os.listdir(directory):
        if not (name.startswith(tuple(prefixes)) if prefixes else False):
            continue
        if not name.endswith(".part"):
            continue
        path = os.path.join(directory, name)
        try:
            st = os.lstat(path)
            import stat as _stat
            if _stat.S_ISREG(st.st_mode):
                os.unlink(path)
                removed.append(path)
        except OSError:
            pass
    if removed:
        state._fsync_dir(directory)
    return removed
