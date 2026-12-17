"""Whole-ZIP firmware pins and the crash-safe verified firmware cache."""
import contextlib
import hashlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import zipfile

from diskos_installer import firmware_catalogue as fw, net_tls, state


class CatalogueTests(unittest.TestCase):
    def test_catalogue_matches_supported_versions(self):
        self.assertEqual(set(fw.CATALOGUE), {"209", "228", "240", "257"})
        self.assertEqual(fw.DEFAULT_VERSION, "257")
        fw.check_consistency()
        for version, pin in fw.CATALOGUE.items():
            with self.subTest(version=version):
                self.assertTrue(pin.url.startswith("https://"))
                self.assertGreater(pin.size, 0)
                self.assertEqual(len(pin.sha256), 64)
                self.assertTrue(pin.name)
                self.assertEqual(net_tls.check_url(pin.url), pin.url)
                self.assertTrue(pin.url.endswith("_v%s.zip" % version))

    def test_catalogue_immutable(self):
        with self.assertRaises(TypeError):
            fw.CATALOGUE["209"] = fw.CATALOGUE["257"]
        with self.assertRaises(AttributeError):
            fw.CATALOGUE["209"].size = 1

    def test_consistency_rejects_drift(self):
        for module, attr in ((fw.imagebuild, "INSTALL_FW"), (fw.imagebuild, "PINNED_ROOTFS"),
                             (fw.basegate, "CATALOGUE")):
            with self.subTest(attr=attr), mock.patch.object(module, attr, {}):
                with self.assertRaisesRegex(RuntimeError, "catalogue.*drift"):
                    fw.check_consistency()
        with mock.patch.object(fw, "CATALOGUE", {}):
            with self.assertRaisesRegex(RuntimeError, "catalogue.*drift"):
                fw.check_consistency()

    def test_catalogue_rejects_bad_entry_and_unknown_version(self):
        bad = fw.CATALOGUE["257"]._replace(sha256="not-a-hash")
        with mock.patch.dict(fw.__dict__, CATALOGUE=dict(fw.CATALOGUE, **{"257": bad})):
            with self.assertRaisesRegex(RuntimeError, "invalid firmware catalogue entry"):
                fw.check_consistency()
        with self.assertRaises(ValueError):
            fw._pin("999")

    def test_unsafe_catalogue_filenames_rejected(self):
        for url in ("https://fiio-firmware.fiio.net/x/..", "https://fiio-firmware.fiio.net/x/a.txt",
                    "https://fiio-firmware.fiio.net/x/a b.zip", "https://fiio-firmware.fiio.net/x/",
                    "https://fiio-firmware.fiio.net/x/%2e%2e.zip", "https://fiio-firmware.fiio.net/x/a.zip?y=1"):
            with self.subTest(url=url):
                pin = fw.CATALOGUE["209"]._replace(url=url)
                with self.assertRaises(ValueError):
                    fw._cache_name(pin)


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="diskos-fw-cache-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        patcher = mock.patch.dict(os.environ,
                                  DISKOS_INSTALLER_HOME=str(self.root / "state"), clear=False)
        patcher.start()
        self.addCleanup(patcher.stop)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("firmware.bin", b"pinned official bytes")
        self.data = buf.getvalue()
        self.pin = fw.Firmware(
            "https://fiio-firmware.fiio.net/DISC/SNOWSKY_DISC_update_test_v240.zip",
            len(self.data), hashlib.sha256(self.data).hexdigest(), "FiiO V2.40")
        p = mock.patch.dict(fw.__dict__, CATALOGUE=dict(fw.CATALOGUE, **{"240": self.pin}))
        p.start()
        self.addCleanup(p.stop)
        self.src = self.root / "original.zip"
        self.src.write_bytes(self.data)

    def firmware_dir(self):
        return Path(state.state_dir()) / "firmware"

    def test_verify_size_hash_and_bounded_reads(self):
        fw.verify(self.src, "240")
        for data in (self.data[:-1], self.data + b"x",
                     bytes([self.data[0] ^ 1]) + self.data[1:]):
            with self.subTest(length=len(data)):
                self.src.write_bytes(data)
                with self.assertRaises(ValueError):
                    fw.verify(self.src, "240")
        self.src.write_bytes(self.data)
        stream = io.BytesIO(self.data + b"x" * 10000)
        with mock.patch("builtins.open", return_value=contextlib.nullcontext(stream)):
            with self.assertRaises(ValueError):
                fw.verify(self.src, "240")
            self.assertEqual(stream.tell(), len(self.data) + 1)

    def test_store_verify_cache_hit_and_corrupt_removal(self):
        self.assertIsNone(fw.cached("240"))
        stored = Path(fw.store(self.src, "240"))
        self.assertEqual(stored.parent, self.firmware_dir())
        self.assertEqual(stored.name, self.pin.url.rsplit("/", 1)[1])
        self.assertEqual(stored.read_bytes(), self.data)
        self.assertEqual(self.src.read_bytes(), self.data)
        self.assertEqual(fw.cached("240"), str(stored))
        stored.write_bytes(bytes([self.data[0] ^ 1]) + self.data[1:])
        self.assertIsNone(fw.cached("240"))
        self.assertFalse(stored.exists())
        self.assertEqual(self.src.read_bytes(), self.data)

    def test_part_files_are_adjacent_unique_and_owned(self):
        a = Path(fw.new_partial("240"))
        b = Path(fw.new_partial("240"))
        self.assertNotEqual(a, b)
        for part in (a, b):
            self.assertEqual(part.read_bytes(), b"")
            self.assertEqual(part.parent, self.firmware_dir())
            self.assertTrue(part.name.startswith(self.pin.url.rsplit("/", 1)[1] + "."))
            self.assertTrue(part.name.endswith(".part"))
        a.unlink()
        b.unlink()

    def test_promote_verifies_publishes_and_rejects_bad_input(self):
        part = Path(fw.new_partial("240"))
        part.write_bytes(self.data)
        path = fw.promote(str(part), "240")
        self.assertEqual(Path(path).read_bytes(), self.data)
        self.assertEqual([p.name for p in self.firmware_dir().iterdir()],
                         [self.pin.url.rsplit("/", 1)[-1]])

        for bad in (self.data[:-1], self.data + b"x",
                    bytes([self.data[0] ^ 1]) + self.data[1:]):
            part = Path(fw.new_partial("240"))
            part.write_bytes(bad)
            with self.assertRaises(ValueError):
                fw.promote(str(part), "240")
            self.assertTrue(part.exists())
            part.unlink()
        foreign = self.root / "elsewhere.part"
        foreign.write_bytes(self.data)
        with self.assertRaises(ValueError):
            fw.promote(str(foreign), "240")
        self.assertTrue(foreign.exists())
        plain = self.firmware_dir() / "plain.zip"
        plain.write_bytes(self.data)
        with self.assertRaises(ValueError):
            fw.promote(str(plain), "240")
        self.assertTrue(plain.exists())

    def test_promote_check_hook_stops_before_publication(self):
        class Stop(Exception):
            pass

        for stop_at in (1, 2, 3):
            with self.subTest(stop_at=stop_at):
                part = Path(fw.new_partial("240"))
                part.write_bytes(self.data)
                calls = []

                def check():
                    calls.append(1)
                    if len(calls) == stop_at:
                        raise Stop

                with mock.patch.object(fw.os, "replace") as replace:
                    with self.assertRaises(Stop):
                        fw.promote(str(part), "240", check=check)
                replace.assert_not_called()
                self.assertEqual(len(calls), stop_at)
                self.assertIsNone(fw.cached("240"))
                part.unlink()

    def test_crash_before_promotion_leaves_no_partial_and_source_unchanged(self):
        with mock.patch.object(fw.os, "replace", side_effect=OSError("simulated crash")):
            with self.assertRaisesRegex(OSError, "simulated crash"):
                fw.store(self.src, "240")
        self.assertIsNone(fw.cached("240"))
        self.assertEqual(list(self.firmware_dir().iterdir()), [])
        self.assertEqual(self.src.read_bytes(), self.data)
        self.assertTrue(Path(fw.store(self.src, "240")).is_file())

    def test_fsync_before_rename_and_reverify_copy(self):
        events = []
        real_replace = os.replace

        def promote(src, dst):
            self.assertEqual(Path(src).parent, Path(dst).parent)
            self.assertEqual(Path(src).read_bytes(), self.data)
            self.assertIn("fsync", events)
            events.append("rename")
            real_replace(src, dst)

        with mock.patch.object(fw.os, "fsync", side_effect=lambda fd: events.append("fsync")), \
                mock.patch.object(fw.os, "replace", side_effect=promote):
            fw.store(self.src, "240")
        self.assertEqual(events[0], "fsync")
        self.assertIn("rename", events)
        self.assertLess(events.index("fsync"), events.index("rename"))

    def test_cleanup_owned_removes_only_partials_and_remove_wipes_cache(self):
        kept = Path(fw.store(self.src, "240"))
        orphan = Path(fw.new_partial("240"))
        orphan.write_bytes(b"partial")
        other = self.firmware_dir() / "unrelated.part"
        other.write_bytes(b"keep")
        removed = fw.cleanup_owned()
        self.assertEqual(removed, [str(orphan)])
        self.assertTrue(kept.exists())
        self.assertTrue(other.exists())
        d, errs = state.wipe_all()
        self.assertEqual(errs, [])
        self.assertFalse(Path(d).exists())
        self.assertFalse(kept.exists())
        self.assertFalse(other.exists())

    def test_cache_uses_safe_owned_name_and_rejects_wrong_bytes(self):
        folder = self.firmware_dir()
        folder.mkdir(parents=True)
        wrong = folder / self.pin.url.rsplit("/", 1)[1]
        wrong.write_bytes(b"wrong bytes")
        self.assertIsNone(fw.cached("240"))
        self.assertFalse(wrong.exists())
        self.assertEqual(Path(fw.store(self.src, "240")), wrong)


if __name__ == "__main__":
    unittest.main()
