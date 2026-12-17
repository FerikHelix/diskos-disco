"""Streaming firmware download against a local fake HTTPS server. No real network."""
import errno
import hashlib
import http.client
import http.server
import os
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
from unittest import mock

from diskos_installer import firmware_catalogue as fw, firmware_download as dl, net_tls, state

PAYLOAD = bytes((i * 7 + i // 251) & 0xFF for i in range(400000))
URL = "https://fiio-firmware.fiio.net/DISC/test_v240.zip"
OTHER = "https://fiio-firmware.oss-us-west-1.aliyuncs.com/DISC/other.zip"
PKI = {}


def setUpModule():
    if not shutil.which("openssl"):
        raise unittest.SkipTest("openssl command not available")
    PKI["dir"] = tmp = tempfile.mkdtemp(prefix="diskos-dl-")

    def run(*args):
        subprocess.run(("openssl",) + args, cwd=tmp, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    run("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "ca.key", "-out", "ca.pem",
        "-days", "2", "-subj", "/CN=diskos test ca",
        "-addext", "basicConstraints=critical,CA:TRUE",
        "-addext", "keyUsage=critical,keyCertSign")
    run("req", "-newkey", "rsa:2048", "-nodes", "-keyout", "srv.key", "-out", "srv.csr",
        "-subj", "/CN=fiio-firmware.fiio.net")
    Path(tmp, "ext.cnf").write_text(
        "subjectAltName=DNS:fiio-firmware.fiio.net,"
        "DNS:fiio-firmware.oss-us-west-1.aliyuncs.com\nbasicConstraints=CA:FALSE\n")
    run("x509", "-req", "-in", "srv.csr", "-CA", "ca.pem", "-CAkey", "ca.key", "-CAcreateserial",
        "-out", "srv.pem", "-days", "2", "-extfile", "ext.cnf")


def tearDownModule():
    shutil.rmtree(PKI.get("dir", ""), True)


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.log.append((self.path, self.headers.get("Host"),
                                self.headers.get("Range"), self.headers.get("Accept-Encoding")))
        try:
            self.server.routes[self.path.split("/")[-1]](self)
        except (OSError, ssl.SSLError):
            self.close_connection = True

    def send_body(self, data, length=None, status=200):
        self.send_response(status)
        self.send_header("Content-Length", str(len(data) if length is None else length))
        self.end_headers()
        self.wfile.write(data)
        self.close_connection = True


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="diskos-dl-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        env = {k: v for k, v in os.environ.items()
               if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}
        env.update(DISKOS_INSTALLER_HOME=str(self.root / "state"), no_proxy="*")
        p = mock.patch.dict(os.environ, env, clear=True)
        p.start()
        self.addCleanup(p.stop)
        pin = fw.Firmware(URL, len(PAYLOAD), hashlib.sha256(PAYLOAD).hexdigest(), "FiiO V2.40")
        p = mock.patch.dict(fw.__dict__, CATALOGUE=dict(fw.CATALOGUE, **{"240": pin}))
        p.start()
        self.addCleanup(p.stop)
        self.release = threading.Event()
        self.addCleanup(self.release.set)
        self.ctx = net_tls.build_context(bundle=os.path.join(PKI["dir"], "ca.pem"), environ={})
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(os.path.join(PKI["dir"], "srv.pem"), os.path.join(PKI["dir"], "srv.key"))
        self.server = Server(("127.0.0.1", 0), Handler)
        self.server.log = []
        self.server.routes = {"test_v240.zip": lambda h: h.send_body(PAYLOAD)}
        self.server.socket = tls.wrap_socket(self.server.socket, server_side=True,
                                             do_handshake_on_connect=False)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        real_connect = socket.create_connection
        p = mock.patch.object(socket, "create_connection",
                              lambda address, *a, **k: real_connect(("127.0.0.1", self.port), *a, **k))
        p.start()
        self.addCleanup(p.stop)
        self.firmware_dir = Path(state.state_dir()) / "firmware"

    def fetch(self, **kw):
        kw.setdefault("context", self.ctx)
        return dl.download("240", **kw)

    def assert_clean(self):
        self.assertEqual(list(self.firmware_dir.iterdir()) if self.firmware_dir.exists() else [], [])
        self.assertIsNone(fw.cached("240"))

    def test_success_streams_exact_bytes_and_promotes(self):
        seen = []
        path = self.fetch(progress=lambda d, t: seen.append((d, t)))
        self.assertEqual(Path(path).read_bytes(), PAYLOAD)
        self.assertEqual(Path(path).name, "test_v240.zip")
        self.assertEqual(fw.cached("240"), path)
        self.assertEqual([p.name for p in self.firmware_dir.iterdir()], ["test_v240.zip"])
        self.assertEqual(seen[0], (0, len(PAYLOAD)))
        self.assertEqual(seen[-1], (len(PAYLOAD), len(PAYLOAD)))
        self.assertTrue(all(b[0] > a[0] for a, b in zip(seen, seen[1:])))
        self.assertGreater(len(seen), 2)
        self.assertEqual(self.server.log,
                         [("/DISC/test_v240.zip", "fiio-firmware.fiio.net", None, "identity")])

    def test_truncated_body(self):
        self.server.routes["test_v240.zip"] = lambda h: h.send_body(PAYLOAD[:150000],
                                                                    length=len(PAYLOAD))
        with self.assertRaises(dl.SizeMismatch):
            self.fetch()
        self.assert_clean()

    def test_oversize_body_is_bounded(self):
        written = []
        real_open = open

        class Counting:
            def __init__(self, f):
                self.f = f

            def write(self, data):
                written.append(len(data))
                return self.f.write(data)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.f.close()

        def chunked(h):
            h.send_response(200)
            h.send_header("Transfer-Encoding", "chunked")
            h.end_headers()
            block = b"x" * 65536
            for _ in range(40):
                h.wfile.write(b"10000\r\n" + block + b"\r\n")
            h.close_connection = True

        self.server.routes["test_v240.zip"] = chunked
        requested, returned = [], []
        real_read1 = http.client.HTTPResponse.read1
        inside = []

        def spy(resp, n=-1):
            if inside:
                return real_read1(resp, n)
            inside.append(1)
            try:
                requested.append(n)
                data = real_read1(resp, n)
                returned.append(len(data))
                return data
            finally:
                inside.pop()

        with mock.patch.object(dl, "_open", lambda p, m: Counting(real_open(p, m))), \
                mock.patch.object(http.client.HTTPResponse, "read1", spy):
            with self.assertRaises(dl.SizeMismatch):
                self.fetch()
        self.assertLessEqual(sum(written), len(PAYLOAD))
        self.assertTrue(requested and max(requested) <= dl.CHUNK)
        self.assertEqual(sum(returned), len(PAYLOAD) + 1)
        for i, n in enumerate(requested):
            self.assertLessEqual(n, len(PAYLOAD) + 1 - sum(returned[:i]))
        self.assert_clean()

    def test_wrong_declared_length_rejected_before_body(self):
        self.server.routes["test_v240.zip"] = lambda h: h.send_body(PAYLOAD + b"x")
        with self.assertRaises(dl.SizeMismatch):
            self.fetch()
        self.assert_clean()

    def test_wrong_hash_rejected_and_part_removed(self):
        bad = bytearray(PAYLOAD)
        bad[1000] ^= 1
        self.server.routes["test_v240.zip"] = lambda h: h.send_body(bytes(bad))
        with self.assertRaises(dl.HashMismatch):
            self.fetch()
        self.assert_clean()

    def test_redirect_within_policy_followed(self):
        def hop(h):
            h.send_response(302)
            h.send_header("Location", OTHER)
            h.send_header("Content-Length", "0")
            h.end_headers()

        def rel(h):
            h.send_response(301)
            h.send_header("Location", "/DISC/final.zip")
            h.send_header("Content-Length", "0")
            h.end_headers()

        self.server.routes.update({
            "test_v240.zip": rel,
            "final.zip": hop,
            "other.zip": lambda h: h.send_body(PAYLOAD),
        })
        path = self.fetch()
        self.assertEqual(Path(path).read_bytes(), PAYLOAD)
        self.assertEqual([e[1] for e in self.server.log], [
            "fiio-firmware.fiio.net",
            "fiio-firmware.fiio.net",
            "fiio-firmware.oss-us-west-1.aliyuncs.com",
        ])

    def test_off_policy_redirects_refused_without_contact(self):
        for target in (
            "http://fiio-firmware.fiio.net/DISC/x.zip",
            "https://evil.example/DISC/x.zip",
            "https://fiio-firmware.fiio.net:8443/x.zip",
            "https://u@fiio-firmware.fiio.net/x.zip",
            "ftp://fiio-firmware.fiio.net/x.zip",
            "https://fiio-firmware.fiio.net.evil.example/x.zip",
        ):
            with self.subTest(target=target):
                self.server.log.clear()

                def hop(h, target=target):
                    h.send_response(302)
                    h.send_header("Location", target)
                    h.send_header("Content-Length", "0")
                    h.end_headers()

                self.server.routes["test_v240.zip"] = hop
                with self.assertRaises(dl.RedirectRefused):
                    self.fetch()
                self.assertEqual(len(self.server.log), 1)
                self.assert_clean()

    def test_redirect_without_target_refused(self):
        def hop(h):
            h.send_response(302)
            h.send_header("Content-Length", "0")
            h.end_headers()

        self.server.routes["test_v240.zip"] = hop
        with self.assertRaises(dl.RedirectRefused):
            self.fetch()

    def test_redirect_loop_is_bounded(self):
        def loop(h):
            h.send_response(302)
            h.send_header("Location", "/test_v240.zip")
            h.send_header("Content-Length", "0")
            h.end_headers()

        self.server.routes["test_v240.zip"] = loop
        with self.assertRaises(dl.RedirectRefused):
            self.fetch()
        self.assertEqual(len(self.server.log), dl.MAX_HOPS + 1)
        self.assert_clean()

    def test_http_status_error(self):
        self.server.routes["test_v240.zip"] = lambda h: h.send_body(b"", length=0, status=404)
        with self.assertRaises(dl.HttpStatusError) as caught:
            self.fetch()
        self.assertEqual(caught.exception.status, 404)
        self.assertEqual(caught.exception.code, "E165")
        self.assert_clean()

    def test_timeout_is_typed_and_cleans_up(self):
        def slow(h):
            self.release.wait(2)
            h.send_body(PAYLOAD)

        self.server.routes["test_v240.zip"] = slow
        with self.assertRaises(dl.Timeout) as caught:
            self.fetch(timeout=0.15, deadline=2)
        self.assertEqual(caught.exception.code, "E162")
        self.assert_clean()

    def test_deadline_is_typed(self):
        ticks = iter((0.0, 100.0, 100.0))
        with self.assertRaises(dl.DeadlineExceeded) as caught:
            self.fetch(deadline=1.0, clock=lambda: next(ticks))
        self.assertEqual(caught.exception.code, "E163")
        self.assert_clean()

    def test_disk_full_is_typed_and_cleans_up(self):
        real_open = open

        class Full:
            def __init__(self, f):
                self.f = f

            def write(self, data):
                raise OSError(errno.ENOSPC, "No space left on device")

            def flush(self):
                pass

            def fileno(self):
                return self.f.fileno()

            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.f.close()

        self.server.routes["test_v240.zip"] = lambda h: h.send_body(PAYLOAD)
        with mock.patch.object(dl, "_open", lambda p, m: Full(real_open(p, m))):
            with self.assertRaises(dl.DiskFull) as caught:
                self.fetch()
        self.assertEqual(caught.exception.code, "E169")
        self.assert_clean()

    def test_cancel_is_prompt_and_restarts_from_zero(self):
        allow = {"cancel": False}
        seen = []

        def progress(done, total):
            seen.append((done, total))
            if done > 0:
                allow["cancel"] = True

        with self.assertRaises(dl.Cancelled) as caught:
            self.fetch(progress=progress, cancel=lambda: allow["cancel"])
        self.assertEqual(caught.exception.code, "E170")
        self.assert_clean()

        # Next attempt starts again from byte zero (no Range header, full body).
        self.server.log.clear()
        path = self.fetch()
        self.assertEqual(Path(path).read_bytes(), PAYLOAD)
        self.assertEqual(self.server.log[0][2], None)

    def test_bad_catalogue_url_is_refused(self):
        with mock.patch.object(dl.net_tls, "check_url",
                               side_effect=net_tls.UrlNotAllowed("bad scheme")):
            with self.assertRaises(dl.RedirectRefused):
                self.fetch()
        self.assert_clean()


if __name__ == "__main__":
    unittest.main()
