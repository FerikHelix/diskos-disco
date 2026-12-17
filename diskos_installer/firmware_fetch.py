# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""Supervised firmware acquisition in a private helper process.

DNS resolution and a blocked TCP connect cannot be interrupted from a thread,
so the GUI/CLI worker never downloads inside itself. `start()` launches a helper
process that runs `firmware_download.download()`, and an `Acquisition` supervises
it over JSON lines on stdin/stdout.

The helper is its own session/process group. Cancellation first asks it to stop
(and clean its `.part`), then kills only that group after a short grace period.
The supervisor also kills it on the overall deadline or after a stall. If the
parent disappears, the helper sees EOF on stdin, cancels, and exits; the parent
removes every reserved cache partial on failure/cancel.
"""

import atexit
import itertools
import json
import os
import queue
import re
import signal
import subprocess
import sys
import threading
import time
import weakref
from typing import NamedTuple

# Running this file directly as the helper (`python -I .../firmware_fetch.py MODE`)
# does not put the installer root on sys.path; add it before package imports.
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from diskos_installer import firmware_catalogue, firmware_download

MODE = "--_diskos-fetch-helper"
TIMEOUT = 15.0
DEADLINE = 1800.0
GRACE = 0.5
DEADLINE_SLACK = 2.0
ORPHAN_EXIT = 3.0
PROGRESS_INTERVAL = 0.1
_MAX_LINE = 1 << 16
_CODE = re.compile(r"E\d{3}\Z")
_ops = itertools.count(1)
_live = weakref.WeakSet()


class UnknownVersion(firmware_download.DownloadError):
    code = "E160"


class Resolution(NamedTuple):
    kind: str
    version: str
    path: str = None
    handle: object = None


def helper_argv():
    if getattr(sys, "frozen", False):
        exe = sys.executable
        if sys.platform == "win32":
            cli = os.path.join(os.path.dirname(exe), "diskos-installer-cli.exe")
            if os.path.isfile(cli):
                exe = cli
        return [exe, MODE]
    return [sys.executable, "-I", os.path.abspath(__file__), MODE]


# ---------------------------------------------------------------- helper side
def _lines(fd):
    buf = b""
    while True:
        try:
            data = os.read(fd, 4096)
        except OSError:
            data = b""
        if not data:
            return
        buf += data
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            yield line.decode("utf-8", "replace")
        if len(buf) > _MAX_LINE:
            return


def helper_main(argv=None, stdin_fd=None, out=None, exit_fn=os._exit):
    """Run one download for a supervising parent. Never parses user commands."""
    args = list(sys.argv[1:] if argv is None else argv)
    if args != [MODE]:
        return 2
    out = out or sys.stdout
    lines = _lines(sys.stdin.fileno() if stdin_fd is None else stdin_fd)
    emit_lock = threading.Lock()

    def emit(**event):
        with emit_lock:
            try:
                out.write(json.dumps(event, separators=(",", ":")) + "\n")
                out.flush()
            except (OSError, ValueError):
                pass

    try:
        cfg = json.loads(next(lines, ""))
        op = cfg["op"]
        version = cfg["version"]
        timeout = float(cfg["timeout"])
        deadline = float(cfg["deadline"])
        if (type(op) is not int or version not in firmware_catalogue.CATALOGUE
                or not 0 < timeout <= 120 or not 0 < deadline <= 7200):
            return 2
        reserved = cfg.get("partial")
        if reserved is not None and not isinstance(reserved, str):
            return 2
    except (ValueError, KeyError, TypeError, OverflowError):
        return 2

    cancel = threading.Event()
    done = threading.Event()
    # Include the parent-reserved path immediately: if the parent vanishes before
    # download() reaches new_partial(), cleanup must still remove this .part.
    tracked = [reserved] if reserved else []

    def remove_tracked():
        for path in list(tracked):
            try:
                os.unlink(path)
            except OSError:
                pass

    def orphan_die():
        if not done.is_set():
            remove_tracked()
            exit_fn(3)

    def watch():
        for line in lines:
            if line.strip() == "cancel":
                cancel.set()
        cancel.set()
        timer = threading.Timer(ORPHAN_EXIT, orphan_die)
        timer.daemon = True
        timer.start()

    threading.Thread(target=watch, daemon=True).start()

    real_new_partial = firmware_catalogue.new_partial
    reserved_paths = [reserved] if reserved else []

    def guarded_new_partial(*args, **kwargs):
        path = reserved_paths.pop() if reserved_paths else real_new_partial(*args, **kwargs)
        if path not in tracked:
            tracked.append(path)
        emit(op=op, ev="partial", path=path)
        return path

    def heartbeat():
        interval = max(0.05, min(1.0, timeout / 2.0))
        while not done.wait(interval):
            emit(op=op, ev="heartbeat")

    threading.Thread(target=heartbeat, daemon=True).start()
    firmware_catalogue.new_partial = guarded_new_partial
    try:
        path = firmware_download.download(
            version,
            progress=lambda d, t: emit(op=op, ev="progress", done=d, total=t),
            cancel=cancel.is_set,
            timeout=timeout,
            deadline=deadline,
        )
        emit(op=op, ev="result", ok=True, path=path)
    except Exception as exc:
        code = getattr(exc, "code", "")
        known = hasattr(exc, "message")
        emit(
            op=op,
            ev="result",
            ok=False,
            code=code if known and _CODE.fullmatch(code) else "E160",
            message=exc.message if known else f"The download helper failed ({type(exc).__name__})",
            action=getattr(exc, "action", None),
            status=getattr(exc, "status", None),
        )
    finally:
        done.set()
        firmware_catalogue.new_partial = real_new_partial
    return 0


# ------------------------------------------------------------ supervisor side
def _kill_all():
    for acq in list(_live):
        acq._kill()


atexit.register(_kill_all)


def _typed(msg):
    classes = {
        c.code: c for c in vars(firmware_download).values()
        if isinstance(c, type) and issubclass(c, firmware_download.DownloadError)
    }
    code = msg.get("code")
    text = str(msg.get("message") or "Download failed")[:300]
    action = msg.get("action")
    action = str(action)[:200] if action else None
    cls = classes.get(code)
    if cls is firmware_download.HttpStatusError and type(msg.get("status")) is int:
        return cls(msg["status"], message=text, action=action)
    if cls is None or cls is firmware_download.HttpStatusError:
        safe_code = code if isinstance(code, str) and _CODE.fullmatch(code) else None
        return firmware_download.DownloadError(text, code=safe_code, action=action)
    return cls(text, action=action)


class Acquisition:
    """One supervised download. wait() returns the cache path or raises DownloadError."""

    def __init__(self, version, on_event, op_id, run_lock, timeout, deadline, stall, argv, interval):
        self.op_id = op_id
        self._cb = on_event
        self._interval = interval
        self._deadline = deadline
        self._stall = stall
        self._cancel = threading.Event()
        self._closed = False
        self._gate = threading.RLock()
        self._life = threading.Lock()
        self._partials = []
        self._path = None
        self._error = None
        self.done = threading.Event()
        self._proc = None
        self._reader = None
        self._thread = None
        pin = firmware_catalogue._pin(version)
        self._cache_dir = os.path.dirname(firmware_catalogue._cache_path(pin))
        try:
            partial = firmware_catalogue.new_partial(version, run_lock)
        except OSError as exc:
            raise firmware_download.DownloadError(
                f"Could not prepare the firmware download cache: {exc}",
                action="check free disk space and folder permissions and retry",
            ) from exc
        self._partials.append(partial)
        cfg = {
            "op": op_id,
            "version": version,
            "timeout": timeout,
            "deadline": deadline,
            "partial": partial,
        }
        kw = {}
        if os.name == "nt":
            kw["creationflags"] = 0x08000200
        else:
            kw["start_new_session"] = True
        try:
            self._proc = subprocess.Popen(
                argv,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                **kw,
            )
            self._proc.stdin.write((json.dumps(cfg) + "\n").encode())
            self._proc.stdin.flush()
        except OSError as exc:
            self._kill()
            self._remove_partials()
            self.done.set()
            raise firmware_download.DownloadError(
                f"Could not start the download helper: {exc}",
                action="check that Python can start child processes and retry",
            ) from exc
        _live.add(self)
        self._queue = queue.Queue()
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()
        self._thread = threading.Thread(target=self._supervise, daemon=True)
        self._thread.start()

    def cancel(self):
        """Stop this acquisition only. No event is delivered after this returns."""
        with self._gate:
            self._cancel.set()

    def wait(self, timeout=None):
        self._thread.join(timeout)
        if self._thread.is_alive():
            raise TimeoutError("acquisition still running")
        if self._error is not None:
            raise self._error
        return self._path

    def _read(self):
        stream = self._proc.stdout
        try:
            while True:
                line = stream.readline(_MAX_LINE + 1)
                if not line:
                    break
                ok = line.endswith(b"\n") and len(line) <= _MAX_LINE
                self._queue.put(line if ok else False)
                if not ok:
                    break
        except (OSError, ValueError):
            pass
        self._queue.put(None)

    def _emit(self, *event):
        with self._gate:
            if self._closed or self._cancel.is_set():
                return
            try:
                self._cb(self.op_id, *event)
            except Exception:
                pass

    def _supervise(self):
        start = last = time.monotonic()
        seen = sent = -1
        verifying = False
        try:
            while self._error is None and self._path is None:
                now = time.monotonic()
                if self._cancel.is_set():
                    self._error = firmware_download.Cancelled("Firmware download cancelled")
                elif now - start >= self._deadline + DEADLINE_SLACK:
                    self._error = firmware_download.DeadlineExceeded(
                        "The download took too long",
                        action="retry, or use the browser download",
                    )
                elif now - last >= self._stall:
                    self._error = firmware_download.Timeout(
                        "The connection timed out",
                        action="check the connection and retry",
                    )
                if self._error is not None:
                    break
                try:
                    raw = self._queue.get(timeout=0.05)
                except queue.Empty:
                    continue
                if raw is None:
                    code = self._proc.returncode
                    self._error = firmware_download.DownloadError(
                        "The download helper stopped unexpectedly%s"
                        % ("" if code is None else f" (exit {code})"),
                        action="retry; if it keeps failing, download the ZIP in a browser",
                    )
                    break
                try:
                    msg = json.loads(raw) if raw else None
                    if not isinstance(msg, dict) or type(msg.get("op")) is not int:
                        raise ValueError
                except ValueError:
                    self._error = firmware_download.DownloadError(
                        "The download helper sent an invalid reply",
                        action="retry; if it keeps failing, download the ZIP in a browser",
                    )
                    break
                if msg["op"] != self.op_id:
                    continue
                ev = msg.get("ev")
                if ev in ("partial", "progress", "heartbeat", "result"):
                    last = time.monotonic()
                if ev == "partial" and isinstance(msg.get("path"), str):
                    self._partials.append(msg["path"])
                elif ev == "heartbeat":
                    pass
                elif ev == "progress":
                    done, total = msg.get("done"), msg.get("total")
                    if (type(done) is int and type(total) is int
                            and 0 <= done <= total and done >= seen
                            and (done == total or now - sent >= self._interval or seen < 0)):
                        seen, sent = done, now
                        self._emit("progress", done, total)
                        if done == total and not verifying:
                            verifying = True
                            self._emit("verifying", done, total)
                elif ev == "result":
                    if msg.get("ok") is True and isinstance(msg.get("path"), str):
                        self._path = msg["path"]
                    else:
                        self._error = _typed(msg)
        finally:
            self._finish()

    def _finish(self):
        with self._gate:
            self._closed = True
            cancelled = self._cancel.is_set()
        if cancelled:
            self._path = None
            self._error = firmware_download.Cancelled("Firmware download cancelled")
        if self._error is None and self._path is None:
            self._error = firmware_download.DownloadError(
                "The download helper stopped unexpectedly",
                action="retry; if it keeps failing, download the ZIP in a browser",
            )
        try:
            if self._error is not None:
                try:
                    self._proc.stdin.write(b"cancel\n")
                    self._proc.stdin.flush()
                except (OSError, ValueError):
                    pass
            if self._reader is not None:
                self._reader.join(GRACE)
        finally:
            self._kill()
            if self._reader is not None:
                self._reader.join(1.0)
            streams = [self._proc.stdin]
            if self._reader is None or not self._reader.is_alive():
                streams.append(self._proc.stdout)
            for stream in streams:
                try:
                    stream.close()
                except (OSError, ValueError):
                    pass
            _live.discard(self)
            self._remove_partials()
            self.done.set()

    def _kill(self):
        proc = self._proc
        if proc is None:
            return
        with self._life:
            if proc.returncode is not None:
                return
            try:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                                   stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=10)
                    proc.kill()
                else:
                    os.killpg(proc.pid, signal.SIGKILL)
                proc.wait(5)
            except (OSError, subprocess.SubprocessError):
                try:
                    proc.wait(timeout=1)
                except (OSError, subprocess.SubprocessError):
                    pass

    def _remove_partials(self):
        cache = os.path.abspath(self._cache_dir)
        for path in self._partials:
            if not isinstance(path, str):
                continue
            if os.path.abspath(os.path.dirname(path)) == cache and path.endswith(".part"):
                try:
                    os.unlink(path)
                except OSError:
                    pass


def start(version, on_event=None, run_lock=None, op_id=None, timeout=TIMEOUT, deadline=DEADLINE,
          stall=None, argv=None, interval=PROGRESS_INTERVAL):
    """Start a supervised download of `version`; return the Acquisition."""
    return Acquisition(
        version,
        on_event or (lambda *args: None),
        next(_ops) if op_id is None else op_id,
        run_lock,
        timeout,
        deadline,
        2 * timeout if stall is None else stall,
        helper_argv() if argv is None else list(argv),
        interval,
    )


def resolve_firmware(version, run_lock=None, on_event=None, **kwargs):
    """Return a cached path or a live supervised acquisition for `version`."""
    if version not in firmware_catalogue.CATALOGUE:
        raise UnknownVersion(
            f"No supported firmware version {version!r}",
            action="choose one of: " + ", ".join(sorted(firmware_catalogue.CATALOGUE)),
        )
    path = firmware_catalogue.cached(version, run_lock)
    if path is not None:
        return Resolution("cached", version, path=path)
    return Resolution("acquiring", version,
                      handle=start(version, on_event, run_lock, **kwargs))


def acquire(version, rep=None, run_lock=None, cancel=None, on_event=None, **kwargs):
    """Return a verified firmware ZIP path, reusing the cache or downloading it.

    `cancel` may be a callable or a threading.Event. `rep` receives phase,
    progress, log and status events when it is a Reporter-compatible object.
    """
    if version not in firmware_catalogue.CATALOGUE:
        raise UnknownVersion(
            f"No supported firmware version {version!r}",
            action="choose one of: " + ", ".join(sorted(firmware_catalogue.CATALOGUE)),
        )
    pin = firmware_catalogue.CATALOGUE[version]
    path = firmware_catalogue.cached(version, run_lock)
    if path is not None:
        if rep is not None:
            rep.log(f"using verified cached {pin.name} firmware ({path})")
        return path

    def event(op_id, kind, *rest):
        if on_event is not None:
            on_event(op_id, kind, *rest)
        if rep is not None:
            if kind == "progress":
                rep.progress(rest[0], rest[1])
            elif kind == "verifying":
                rep.status("Verifying the downloaded firmware checksum")

    if rep is not None:
        rep.phase(f"Downloading {pin.name} firmware")
        rep.status(f"Downloading {pin.name} firmware from FiiO ({pin.size // (1 << 20)} MB)")

    acq = start(version, event, run_lock, **kwargs)

    def is_cancelled():
        if cancel is None:
            return False
        if hasattr(cancel, "is_set"):
            return cancel.is_set()
        return bool(cancel())

    if cancel is not None:
        def watch_cancel():
            while not acq.done.wait(0.05):
                if is_cancelled():
                    acq.cancel()
                    break
        threading.Thread(target=watch_cancel, daemon=True).start()
    try:
        result = acq.wait()
    except firmware_download.DownloadError:
        raise
    if rep is not None:
        rep.log(f"verified {pin.name} firmware saved in the installer cache")
    return result


if __name__ == "__main__":
    # Isolated source launch: import only this installer's package.
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.exit(helper_main())
