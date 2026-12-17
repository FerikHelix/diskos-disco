# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""Windows host gates: run lock, native tool names, platform support and PE closure."""
import struct
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from diskos_installer import bundle, platform_probe
from diskos_installer.__main__ import _Lock


class FakeMutexAPI:
    def __init__(self, wait=0, handle=10):
        self.events = []
        self.wait = wait
        self.handle = handle

    def CreateMutexExW(self, attrs, name, flags, access):
        self.events.append(("create", name, flags, access))
        return self.handle

    def WaitForSingleObject(self, handle, timeout):
        self.events.append(("wait", handle, timeout))
        return self.wait

    def ReleaseMutex(self, handle):
        self.events.append(("release", handle))
        return 1

    def CloseHandle(self, handle):
        self.events.append(("close", handle))
        return 1


class WindowsMutexTests(unittest.TestCase):
    def test_mutex_contention_abandonment_and_release(self):
        for result in (0, 0x80, 0x102, 0xFFFFFFFF):
            api = FakeMutexAPI(result)
            lock = _Lock(windows=True, api=api)
            if result in (0, 0x80):
                with lock:
                    pass
                self.assertIn(("release", 10), api.events)
            else:
                with self.assertRaises(SystemExit):
                    lock.__enter__()
                self.assertNotIn(("release", 10), api.events)
            self.assertEqual(api.events[0], ("create", "Global\\diskos-installer", 0, 0x100001))
            self.assertIn(("close", 10), api.events)
        self.assertEqual(_Lock(windows=False).path, "/tmp/diskos-installer.lock")


class PlatformSupportTests(unittest.TestCase):
    def test_windows_requires_native_x64_cpython(self):
        with mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")), \
                mock.patch.object(platform_probe, "windows_native_runtime", return_value=True):
            self.assertTrue(platform_probe.is_supported())
            self.assertEqual(platform_probe.host_status(), "supported")
        with mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")), \
                mock.patch.object(platform_probe, "windows_native_runtime", return_value=False):
            self.assertFalse(platform_probe.is_supported())
            self.assertIn("unsupported Windows", platform_probe.host_status())
        with mock.patch.object(platform_probe, "host", return_value=("windows", "arm64")):
            self.assertFalse(platform_probe.is_supported())

    def test_linux_and_macos_remain_supported(self):
        for host in (("linux", "x86_64"), ("macos", "arm64")):
            with mock.patch.object(platform_probe, "host", return_value=host):
                self.assertTrue(platform_probe.is_supported())


class WindowsBundleTests(unittest.TestCase):
    def test_exe_suffix_no_system_fallback_and_manifest_error(self):
        with tempfile.TemporaryDirectory(prefix="diskos-winvendor-") as tmp, \
                mock.patch.object(bundle, "resource_root", return_value=tmp), \
                mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")):
            vendor = Path(tmp) / "vendor" / "windows-x86_64"
            vendor.mkdir(parents=True)
            (vendor / "usbboot.exe").write_bytes(b"exe")
            self.assertEqual(bundle.native("usbboot"), str(vendor / "usbboot.exe"))
            self.assertTrue(bundle.is_vendored(str(vendor / "usbboot.exe")))
            with mock.patch.object(bundle, "_which_abs", side_effect=AssertionError("PATH fallback used")):
                self.assertIsNone(bundle.native("mksquashfs", required=False))
                with self.assertRaises(bundle.PreflightError) as caught:
                    bundle.native("mksquashfs")
            self.assertEqual(caught.exception.code, "E102")
            self.assertIn("windows", caught.exception.action)
            self.assertEqual(bundle.native_build_script("squashfs"), "build/build-windows-tools.sh")

    def test_native_env_requires_explicit_tool_and_public_path(self):
        with mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")), \
                tempfile.TemporaryDirectory(prefix="diskos-winenv-") as tmp:
            with self.assertRaises(ValueError):
                bundle.native_env(None)
            exe = Path(tmp) / "tool.exe"
            exe.write_bytes(b"")
            with mock.patch.object(bundle, "_verify_windows_dlls") as verify:
                env = bundle.native_env(str(exe))
            verify.assert_called_once_with(str(exe))
            self.assertEqual(env["PATH"], tmp)


if __name__ == "__main__":
    unittest.main()
