# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""Windows flash preflight, manifest/DLL checks and sleep inhibition (mocked)."""
import ctypes
import hashlib
import json
import queue
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from diskos_installer import bundle, flasher, platform_probe, windows_usb
from diskos_installer.reporter import QueueReporter


def row(instance=r"USB\VID_A108&PID_EAEF\DISC"):
    return dict(instance_id=instance, problem_code=0, service="WINUSB",
                inf="winusb.inf", provider="Microsoft", location_paths=["USBROOT(0)#USB(1)"])


def pe(imports):
    data = bytearray(1024)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 60, 128)
    data[128:132] = b"PE\0\0"
    struct.pack_into("<H", data, 134, 1)
    struct.pack_into("<H", data, 148, 240)
    struct.pack_into("<H", data, 152, 0x20b)
    struct.pack_into("<II", data, 272, 0x1000, 100)
    struct.pack_into("<4I", data, 400, 512, 0x1000, 512, 512)
    pos = 700
    for i, name in enumerate(imports):
        raw = name.encode() + b"\0"
        struct.pack_into("<I", data, 512 + i * 20 + 12, 0x1000 + pos - 512)
        data[pos:pos + len(raw)] = raw
        pos += len(raw)
    return data


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="diskos-winflash-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.image = self.root / "image.bin"
        with self.image.open("wb") as stream:
            stream.write(b"hsqs")
            stream.truncate(flasher.IMG_SIZE)
        self.rep = QueueReporter(queue.Queue())
        self.patches = []

        def patch(obj, name, **kw):
            p = mock.patch.object(obj, name, **kw)
            p.start()
            self.patches.append(p)
            return p

        patch(platform_probe, "host", return_value=("windows", "x86_64"))
        patch(flasher, "flash_eligible", return_value=True)
        patch(bundle, "verify_windows_flash_bundle")
        patch(flasher, "_probe_helpers")
        patch(bundle, "native", return_value="C:\\bundle\\usbboot.exe")
        patch(bundle, "native_env", return_value={"PATH": "C:\\bundle"})
        self.inventory = patch(windows_usb, "inventory", return_value=dict(
            state="winusb", count=1, present=[row()], phantom=[]))
        good = json.dumps(dict(schema=1, status="raw", count=1, error=0, length=5,
                               hex="5832303030", instance_id=row()["instance_id"]))
        self.run = patch(flasher.subprocess, "run",
                         return_value=subprocess.CompletedProcess([], 0, good))

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()

    def test_success_checks_bundle_inventory_and_exact_opened_identity(self):
        flasher.preflight(str(self.image), self.rep)
        bundle.verify_windows_flash_bundle.assert_called_once_with()
        self.assertEqual(self.inventory.call_count, 2)
        self.assertEqual(self.run.call_args.args[0],
                         ["C:\\bundle\\usbboot.exe", "--native-diagnostic"])
        self.assertEqual(self.run.call_args.kwargs["env"], {"PATH": "C:\\bundle"})

    def test_inventory_error_codes_fail_closed(self):
        cases = [
            (dict(state="absent", count=0, present=[], phantom=[]), "E110"),
            (dict(state="ambiguous", count=2, present=[row(), row(r"USB\VID_A108&PID_EAEF\2")], phantom=[]), "E111"),
            (dict(state="driver", count=1, present=[row() | {"problem_code": 28}], phantom=[]), "E114"),
        ]
        for inv, code in cases:
            with self.subTest(code=code):
                self.inventory.return_value = inv
                with self.assertRaises(flasher.FlashError) as caught:
                    flasher.preflight(str(self.image), self.rep)
                self.assertEqual(caught.exception.code, code)
                self.assertTrue(caught.exception.action)
        self.inventory.side_effect = OSError("enumeration failed")
        with self.assertRaises(flasher.FlashError) as caught:
            flasher.preflight(str(self.image), self.rep)
        self.assertEqual(caught.exception.code, "E112")
        self.run.assert_not_called()

    def test_bad_or_changed_access_reply_is_never_accepted(self):
        for reply in ("{}", json.dumps(dict(schema=1, status="raw", count=1, error=0,
                                            length=5, hex="0000000000", instance_id=row()["instance_id"]))):
            self.run.return_value = subprocess.CompletedProcess([], 0, reply)
            with self.subTest(reply=reply), self.assertRaises(flasher.FlashError) as caught:
                flasher.preflight(str(self.image), self.rep)
            self.assertEqual(caught.exception.code, "E115")
        good = json.dumps(dict(schema=1, status="raw", count=1, error=0, length=5,
                               hex="5832303030", instance_id=r"USB\VID_A108&PID_EAEF\OTHER"))
        self.run.return_value = subprocess.CompletedProcess([], 0, good)
        with self.assertRaises(flasher.FlashError) as caught:
            flasher.preflight(str(self.image), self.rep)
        self.assertEqual(caught.exception.code, "E115")

    def test_device_changing_after_diagnostic_is_refused_e126(self):
        changed = dict(state="winusb", count=1, present=[row(r"USB\VID_A108&PID_EAEF\OTHER")], phantom=[])
        self.inventory.side_effect = None
        self.inventory.return_value = dict(state="winusb", count=1, present=[row()], phantom=[])
        # second inventory returns a different instance
        self.inventory.side_effect = [dict(state="winusb", count=1, present=[row()], phantom=[]), changed]
        with self.assertRaises(flasher.FlashError) as caught:
            flasher.preflight(str(self.image), self.rep)
        self.assertEqual(caught.exception.code, "E126")

    def test_bundle_verification_refusal_propagates_e117(self):
        bundle.verify_windows_flash_bundle.side_effect = flasher.FlashError("stale", code="E117")
        with self.assertRaises(flasher.FlashError) as caught:
            flasher.preflight(str(self.image), self.rep)
        self.assertEqual(caught.exception.code, "E117")


class ManifestAndDllTests(unittest.TestCase):
    def test_math_manifest_accepts_space_and_star_and_rejects_drift(self):
        with tempfile.TemporaryDirectory(prefix="diskos-winmanifest-") as tmp:
            root = Path(tmp)
            vendor = root / "vendor" / "windows-x86_64"
            vendor.mkdir(parents=True)
            sources = {"src/usbboot/usbboot.c": b"source", "build/build-windows-tools.sh": b"script",
                       "build/windows-build.lock": b"lock"}
            for name, data in sources.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            (vendor / "usbboot.exe").write_bytes(b"exe")
            manifest = vendor / "MANIFEST.txt"

            def write(inputs, outputs):
                manifest.write_text(
                    "\nInput SHA256 (paths relative to installer):\n" + inputs +
                    "\nOutput SHA256:\n" + outputs, encoding="ascii")

            in_lines = "".join(hashlib.sha256(v).hexdigest() + "  " + n + "\n" for n, v in sources.items())
            out_good = hashlib.sha256(b"exe").hexdigest() + "  usbboot.exe\n"
            with mock.patch.object(bundle, "resource_root", return_value=str(root)), \
                    mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")):
                write(in_lines, out_good)
                bundle.verify_windows_flash_bundle()
                write(in_lines.replace("  ", " *"), out_good.replace("  ", " *"))
                bundle.verify_windows_flash_bundle()
                for bad_in, bad_out in (
                    (in_lines * 2, out_good),
                    (in_lines, out_good.replace("exe", "bad")),
                    (in_lines, "0" * 64 + "  usbboot.exe\n"),
                    (in_lines, "0" * 64 + " *usbboot.exe\n"),
                    (in_lines.replace("  ", " "), out_good),
                ):
                    write(bad_in, bad_out)
                    with self.assertRaises(flasher.FlashError) as caught:
                        bundle.verify_windows_flash_bundle()
                    self.assertEqual(caught.exception.code, "E117")
                    self.assertIn("build-windows-tools.sh", caught.exception.action)

    def test_dll_closure_rejects_missing_shadow_and_delay_import(self):
        with tempfile.TemporaryDirectory(prefix="diskos-windll-") as tmp:
            root = Path(tmp)
            exe = root / "tool.exe"
            exe.write_bytes(pe(["KERNEL32.dll", "Private.dll"]))
            dll = root / "Private.dll"
            dll.write_bytes(pe(["KERNEL32.dll"]))
            with mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")):
                tool = bundle.native_env(str(exe))
                self.assertEqual(tool["PATH"], str(root))
            dll.unlink()
            with self.assertRaises(FileNotFoundError):
                bundle._verify_windows_dlls(exe)
            dll.write_bytes(pe(["KERNEL32.dll"]))
            (root / "KERNEL32.dll").write_bytes(pe([]))
            with self.assertRaisesRegex(ValueError, "shadows an OS name"):
                bundle._verify_windows_dlls(exe)
            (root / "KERNEL32.dll").unlink()
            delayed = pe(["KERNEL32.dll"])
            struct.pack_into("<II", delayed, 152 + 112 + 13 * 8, 0x1000, 32)
            exe.write_bytes(delayed)
            with self.assertRaisesRegex(ValueError, "delay imports"):
                bundle._verify_windows_dlls(exe)

    def test_msys_path_conversion_and_rejection(self):
        with mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")):
            self.assertEqual(bundle.msys_path(r"C:\Users\me\firmware.zip"),
                             "/cygdrive/c/Users/me/firmware.zip")
            for bad in ("relative\\path", r"\\server\share\x", "C:", "C:relative",
                        "C:\\bad\nname", ""):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    bundle.msys_path(bad)
        with mock.patch.object(platform_probe, "host", return_value=("linux", "x86_64")):
            self.assertEqual(bundle.msys_path("/tmp/x"), "/tmp/x")


class SleepInhibitorTests(unittest.TestCase):
    class API:
        def __init__(self, ok=1):
            self.ok = ok
            self.calls = []
            self.SetThreadExecutionState = self._set

        def _set(self, flags):
            self.calls.append(flags)
            return self.ok if flags == 0x80000001 else self.ok

    def test_holds_and_releases_sleep_request(self):
        api = self.API()
        with flasher._sleep_inhibited(host="windows", api=api):
            self.assertEqual(api.calls, [0x80000001])
        self.assertEqual(api.calls, [0x80000001, 0x80000000])

    def test_failed_sleep_inhibition_is_e116_and_prelaunch(self):
        api = self.API(ok=0)
        with self.assertRaises(flasher.FlashError) as caught:
            with flasher._sleep_inhibited(host="windows", api=api):
                pass
        self.assertEqual(caught.exception.code, "E116")
        self.assertIn("nothing was sent", caught.exception.action)


if __name__ == "__main__":
    unittest.main()
