"""Supervised firmware download helper: cancellation, failures and cleanup."""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from unittest import mock

from diskos_installer import firmware_catalogue as fw
from diskos_installer import firmware_download as dl
from diskos_installer import firmware_fetch as ff
from diskos_installer import state

FAKE_HELPER = textwrap.dedent(r'''
    import json, os, subprocess, sys, time
    cfg = json.loads(sys.stdin.readline())
    op, partial, d = cfg["op"], cfg["partial"], os.environ["FAKE_DIR"]
    mode = os.environ["FAKE"]
    def send(**event):
        sys.stdout.write(json.dumps(event) + "\n")
        sys.stdout.flush()
    def finish(ok=True, **kw):
        if ok:
            final = os.path.join(os.path.dirname(partial), "test_v240.zip")
            try:
                os.replace(partial, final)
            except OSError:
                final = partial
            send(op=op, ev="result", ok=True, path=final)
        else:
            send(op=op, ev="result", ok=False, **kw)
    if mode == "ok":
        send(op=op, ev="partial", path=partial)
        for n in (0, 10, 50, 100):
            send(op=op, ev="progress", done=n, total=100)
        finish()
    elif mode == "stale":
        send(op=op + 1000, ev="progress", done=5, total=100)
        send(op=op + 1000, ev="result", ok=False, code="E161", message="stale")
        send(op=op, ev="progress", done=1, total=100)
        finish()
    elif mode == "fail":
        finish(False, code=os.environ["CODE"], message="boom", action="act", status=404)
    elif mode == "crash":
        sys.exit(3)
    elif mode == "garbage":
        print("not json", flush=True)
        time.sleep(60)
    elif mode == "ignore_cancel":
        second = os.path.join(os.path.dirname(partial), "extra.zip.2.part")
        open(second, "wb").close()
        send(op=op, ev="partial", path=partial)
        send(op=op, ev="partial", path=second)
        while True:
            sys.stdout.write(json.dumps({"op": op, "ev": "heartbeat"}) + "\n")
            sys.stdout.flush()
            time.sleep(0.05)
    elif mode == "silent":
        send(op=op, ev="heartbeat")
        time.sleep(60)
    elif mode == "record":
        with open(os.path.join(d, "sizes"), "a") as fh:
            fh.write(str(os.path.getsize(partial)) + "\n")
        finish(False, code="E161", message="retry")
    elif mode == "grandchild":
        g = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(8)"])
        with open(os.path.join(d, "grandchild"), "w") as fh:
            fh.write(str(g.pid))
        finish()
''').lstrip()


class FakeHelperBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="diskos-fetch-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.helper = self.root / "helper.py"
        self.helper.write_text(FAKE_HELPER)
        self.mode = "ok"
        p = mock.patch.dict(os.environ, {
            "DISKOS_INSTALLER_HOME": str(self.root / "state"),
            "FAKE": self.mode,
            "FAKE_DIR": str(self.root),
        })
        p.start()
        self.addCleanup(p.stop)
        pin = fw.Firmware("https://fiio-firmware.fiio.net/DISC/test_v240.zip",
                          1234, "0" * 64, "FiiO V2.40")
        p = mock.patch.dict(fw.__dict__, CATALOGUE=dict(fw.CATALOGUE, **{"240": pin}))
        p.start()
        self.addCleanup(p.stop)
        self.firmware_dir = Path(state.state_dir()) / "firmware"

    def helper_mode(self, mode):
        os.environ["FAKE"] = mode

    def start(self, **kw):
        kw.setdefault("argv", [sys.executable, str(self.helper)])
        kw.setdefault("timeout", 2.0)
        kw.setdefault("deadline", 10.0)
        kw.setdefault("interval", 0)
        return ff.start("240", run_lock=None, **kw)

    def assert_no_partials(self):
        if self.firmware_dir.exists():
            self.assertEqual([p.name for p in self.firmware_dir.iterdir()
                              if p.name.endswith(".part")], [])


class AcquisitionTests(FakeHelperBase):
    def test_success_progress_and_cleanup(self):
        seen = []
        events = []
        acq = self.start(on_event=lambda op, kind, *rest: events.append((kind,) + rest))
        path = acq.wait(5)
        self.assertTrue(path.endswith("test_v240.zip"))
        self.assertTrue(Path(path).exists())
        self.assertEqual(Path(path).read_bytes(), b"")
        self.assertEqual([e[0] for e in events].count("progress"), 4)
        self.assertIn("verifying", [e[0] for e in events])
        self.assert_no_partials()

    def test_stale_operation_events_are_ignored(self):
        self.helper_mode("stale")
        acq = self.start()
        path = acq.wait(5)
        self.assertTrue(path.endswith("test_v240.zip"))

    def test_typed_remote_errors(self):
        for mode, env, cls in (("fail", {"CODE": "E164"}, dl.TlsError),
                               ("fail", {"CODE": "E170"}, dl.Cancelled)):
            with self.subTest(code=env["CODE"]):
                self.helper_mode(mode)
                os.environ["CODE"] = env["CODE"]
                acq = self.start()
                with self.assertRaises(cls) as caught:
                    acq.wait(5)
                self.assertEqual(caught.exception.code, env["CODE"])
                self.assert_no_partials()

    def test_http_status_error_keeps_status(self):
        self.helper_mode("fail")
        os.environ["CODE"] = "E165"
        acq = self.start()
        with self.assertRaises(dl.HttpStatusError) as caught:
            acq.wait(5)
        self.assertEqual(caught.exception.status, 404)
        self.assertEqual(caught.exception.message, "boom")
        self.assertEqual(caught.exception.action, "act")

    def test_helper_crash_and_garbage_are_typed_errors(self):
        self.helper_mode("crash")
        acq = self.start()
        with self.assertRaises(dl.DownloadError) as caught:
            acq.wait(5)
        self.assertIn("stopped unexpectedly", caught.exception.message)
        self.assert_no_partials()

        self.helper_mode("garbage")
        acq = self.start(stall=5.0)
        with self.assertRaises(dl.DownloadError) as caught:
            acq.wait(5)
        self.assertIn("invalid reply", caught.exception.message)
        self.assert_no_partials()

    def test_cancel_is_prompt_and_kills_and_cleans_partial(self):
        self.helper_mode("ignore_cancel")
        acq = self.start(timeout=2.0, stall=5.0)
        time.sleep(0.15)  # let the helper announce both partials
        t0 = time.monotonic()
        acq.cancel()
        with self.assertRaises(dl.Cancelled):
            acq.wait(5)
        self.assertLess(time.monotonic() - t0, 2.0)
        self.assert_no_partials()
        self.assertEqual(sorted(p.name for p in self.firmware_dir.iterdir()), [])

    def test_stall_timeout_and_grandchild_killed(self):
        self.helper_mode("silent")
        acq = self.start(stall=0.25, timeout=2.0)
        with self.assertRaises(dl.Timeout) as caught:
            acq.wait(5)
        self.assertEqual(caught.exception.code, "E162")
        self.assert_no_partials()

        self.helper_mode("grandchild")
        acq = self.start()
        path = acq.wait(5)
        self.assertTrue(path.endswith("test_v240.zip"))
        pid_file = self.root / "grandchild"
        self.assertTrue(pid_file.exists())
        pid = int(pid_file.read_text())
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            try:
                os.kill(pid, 0)
            except OSError:
                break
            time.sleep(0.02)
        else:
            self.fail("grandchild helper descendant was not killed")

    def test_failed_attempt_restarts_next_time_from_empty_partial(self):
        self.helper_mode("record")
        for _ in range(2):
            acq = self.start()
            with self.assertRaises(dl.NetworkError):
                acq.wait(5)
            self.assert_no_partials()
        self.assertEqual((self.root / "sizes").read_text().splitlines(), ["0", "0"])

    def test_startup_failure_cleans_reserved_partial(self):
        acq_partial = None
        bad_argv = [str(self.root / "does-not-exist")]
        with self.assertRaises(dl.DownloadError) as caught:
            ff.start("240", argv=bad_argv, run_lock=None)
        self.assertIn("Could not start the download helper", caught.exception.message)
        # No reserved partial may remain in the cache directory.
        if self.firmware_dir.exists():
            self.assertEqual(list(self.firmware_dir.iterdir()), [])


class ResolveAcquireTests(FakeHelperBase):
    def test_resolve_uses_cache_and_starts_acquisition(self):
        import hashlib
        data = b"x" * 1234
        pin = fw.CATALOGUE["240"]._replace(size=len(data),
                                           sha256=hashlib.sha256(data).hexdigest())
        with mock.patch.dict(fw.__dict__, CATALOGUE=dict(fw.CATALOGUE, **{"240": pin})):
            part = Path(fw.new_partial("240"))
            part.write_bytes(data)
            cached = fw.promote(str(part), "240")
            res = ff.resolve_firmware("240")
            self.assertEqual(res.kind, "cached")
            self.assertEqual(res.path, cached)
            self.assertEqual(ff.acquire("240"), cached)
            os.unlink(cached)

            self.helper_mode("ignore_cancel")
            res = ff.resolve_firmware("240")
            self.assertEqual(res.kind, "acquiring")
            self.assertIsNotNone(res.handle)
            res.handle.cancel()
            with self.assertRaises(dl.Cancelled):
                res.handle.wait(5)
        self.assert_no_partials()

    def test_unknown_version_rejected(self):
        with self.assertRaises(ff.UnknownVersion):
            ff.resolve_firmware("999")
        with self.assertRaises(ff.UnknownVersion):
            ff.acquire("999")

    def test_acquire_cancel_event_and_reporter(self):
        class Rep:
            def __init__(self):
                self.phases, self.statuses, self.logs, self.progress = [], [], [], []

            def phase(self, name, destructive=False):
                self.phases.append(name)

            def status(self, message):
                self.statuses.append(message)

            def log(self, line):
                self.logs.append(line)

            def progress(self, done, total):
                self.progress.append((done, total))

        self.helper_mode("ignore_cancel")
        rep = Rep()
        ev = threading.Event()
        threading.Timer(0.15, ev.set).start()
        with self.assertRaises(dl.Cancelled):
            ff.acquire("240", rep=rep, cancel=ev, run_lock=None,
                       argv=[sys.executable, str(self.helper)], timeout=2.0, stall=5.0)
        self.assertTrue(any("download" in p.lower() for p in rep.phases))
        self.assert_no_partials()


class HelperEntryTests(unittest.TestCase):
    def test_helper_rejects_wrong_argv(self):
        self.assertEqual(ff.helper_main(argv=[]), 2)
        self.assertEqual(ff.helper_main(argv=["not-the-mode"]), 2)

    def test_orphan_parent_eof_cleans_reserved_partial_and_exits(self):
        with tempfile.TemporaryDirectory(prefix="diskos-orphan-") as tmp:
            partial = os.path.join(tmp, "reserved.zip.part")
            open(partial, "wb").close()
            r, w = os.pipe()
            out = io.StringIO()
            exits = []
            release = threading.Event()

            def fake_download(version, **kw):
                release.wait(2)
                raise dl.Cancelled("cancelled")

            try:
                payload = json.dumps({"op": 9, "version": "257", "timeout": 1.0,
                                      "deadline": 5.0, "partial": partial}) + "\n"
                os.write(w, payload.encode())
                os.close(w)
                w = -1
                result = {}
                with mock.patch.object(ff, "ORPHAN_EXIT", 0.05), \
                        mock.patch.object(dl, "download", fake_download):
                    thread = threading.Thread(
                        target=lambda: result.setdefault(
                            "rc", ff.helper_main(argv=[ff.MODE], stdin_fd=r, out=out,
                                                 exit_fn=lambda code: exits.append(code))),
                        daemon=True,
                    )
                    thread.start()
                    deadline = time.monotonic() + 2.0
                    while not exits and time.monotonic() < deadline:
                        time.sleep(0.02)
                    self.assertEqual(exits, [3])
                    self.assertFalse(os.path.exists(partial))
                    release.set()
                    thread.join(2)
            finally:
                if w >= 0:
                    os.close(w)
                os.close(r)
            self.assertEqual(result.get("rc"), 0)

    def test_helper_emits_json_result_for_a_download(self):
        r, w = os.pipe()
        out = io.StringIO()
        try:
            payload = json.dumps({"op": 7, "version": "257", "timeout": 1.0,
                                  "deadline": 5.0, "partial": None}) + "\n"
            os.write(w, payload.encode())
            with mock.patch.object(dl, "download",
                                   lambda version, **kw: (kw["progress"](0, 10), "/cache/x.zip")[1]):
                rc = ff.helper_main(argv=[ff.MODE], stdin_fd=r, out=out)
        finally:
            os.close(w)
            os.close(r)
        self.assertEqual(rc, 0)
        events = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual([e["ev"] for e in events], ["progress", "result"])
        self.assertEqual(events[0]["op"], 7)
        self.assertEqual(events[-1], {"op": 7, "ev": "result", "ok": True, "path": "/cache/x.zip"})


if __name__ == "__main__":
    unittest.main()
