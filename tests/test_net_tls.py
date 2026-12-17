"""TLS context and exact-host firmware URL allowlist."""
import os
import ssl
import tempfile
import unittest

from diskos_installer import errors, firmware_catalogue as fw, net_tls

GOOD = (
    "https://fiio-firmware.fiio.net/DISC/x.zip",
    "https://fiio-firmware.oss-us-west-1.aliyuncs.com/DISC/x.zip",
    "https://fiio-firmware.fiio.net:443/DISC/x.zip",
    "HTTPS://FIIO-Firmware.FiiO.net/DISC/x.zip",
    "https://fiio-firmware.fiio.net",
)
BAD = (
    "http://fiio-firmware.fiio.net/DISC/x.zip",
    "https://fiio-firmware.fiio.net:8443/DISC/x.zip",
    "https://fiio-firmware.fiio.net:/DISC/x.zip",
    "https://user@fiio-firmware.fiio.net/x",
    "https://user:pw@fiio-firmware.fiio.net/x",
    "https://fiio-firmware.fiio.net@evil.example/x",
    "https://evil.example\\@fiio-firmware.fiio.net/x",
    "https://fiio-firmware.fiio.net.evil.com/x",
    "https://evilfiio-firmware.fiio.net/x",
    "https://www.fiio-firmware.fiio.net/x",
    "https://sub.fiio-firmware.oss-us-west-1.aliyuncs.com/x",
    "https://fiio-firmware.fiio.net./x",
    "https://fiio-firmware.fiio.net%2eevil.com/x",
    "https://fiio-firmware.fiio.net\t.evil.com/x",
    "https://fiio-firmware.fiio.net /x",
    "https://f\u0131io-firmware.fiio.net/x",
    "https://fiio-firmware.fiio.net\uff0eevil.com/x",
    "https://xn--fiio-firmware-x.fiio.net/x",
    "https://127.0.0.1/x", "https://[::1]/x", "https://localhost/x",
    "https://forum.example/x", "ftp://fiio-firmware.fiio.net/x",
    "//fiio-firmware.fiio.net/x", "/DISC/x.zip", "", "https://",
    None, b"https://fiio-firmware.fiio.net/",
)


class UrlAllowlistTests(unittest.TestCase):
    def test_accept(self):
        for url in GOOD:
            with self.subTest(url=url):
                self.assertEqual(net_tls.check_url(url), url)

    def test_reject(self):
        for url in BAD:
            with self.subTest(url=url):
                with self.assertRaises(net_tls.UrlNotAllowed):
                    net_tls.check_url(url)

    def test_hosts_are_exact_and_catalogue_urls_pass(self):
        self.assertEqual(sorted(net_tls.ALLOWED_HOSTS),
                         ["fiio-firmware.fiio.net",
                          "fiio-firmware.oss-us-west-1.aliyuncs.com"])
        self.assertIsInstance(net_tls.ALLOWED_HOSTS, frozenset)
        for pin in fw.CATALOGUE.values():
            net_tls.check_url(pin.url)


class ContextTests(unittest.TestCase):
    def test_verified_context_uses_system_roots(self):
        ctx = net_tls.build_context(environ={})
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)
        self.assertGreaterEqual(ctx.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertGreater(ctx.cert_store_stats()["x509_ca"], 0)

    def test_invalid_explicit_bundle_fails_clearly(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "missing.pem")
            with self.assertRaises(errors.PreflightError) as caught:
                net_tls.build_context(bundle=missing, environ={})
            self.assertEqual(caught.exception.code, "E150")
            bad = os.path.join(tmp, "bad.pem")
            with open(bad, "w") as stream:
                stream.write("not a certificate\n")
            with self.assertRaises(errors.PreflightError) as caught:
                net_tls.build_context(bundle=bad, environ={})
            self.assertEqual(caught.exception.code, "E150")

    def test_custom_ca_env_must_exist_and_is_additive(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad.pem")
            with open(bad, "w") as stream:
                stream.write("junk\n")
            with self.assertRaises(errors.PreflightError):
                net_tls.build_context(environ={"SSL_CERT_FILE": bad})
            # Empty means unset; it never disables verification.
            ctx = net_tls.build_context(environ={"SSL_CERT_FILE": ""})
            self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)


if __name__ == "__main__":
    unittest.main()
