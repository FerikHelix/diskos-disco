# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""Windows build pins, source verification and licence agreement."""
import hashlib
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WindowsBuildPinTests(unittest.TestCase):
    def test_lock_records_exact_archive_hashes(self):
        lock = (ROOT / "build/windows-build.lock").read_text()
        for name, digest in (
            ("squashfs-tools_4.6.1.orig.tar.gz", "94201754b36121a9f022a190c75f718441df15402df32c2b520ca331a107511c"),
            ("lzo2_2.10.orig.tar.gz", "c0f892943208266f9b6543b3ae308fab6284c5c90e627931446fb49b4221a072"),
            ("libusb-1.0_1.0.27.orig.tar.bz2", "ffaa41d741a8a3bee244ac8e54a72ea05bf2879663c098c82fc5757853441575"),
            ("msys2-squashfs.patch", "f1748ee1418fd7cc2773b7d7c9260ac6c3e8fd36b801988f2ce7bc9651929b8e"),
            ("msys2-runtime-3.6.10-6.src.tar.zst", "1d06b1482199ca8adaea770c4b596ec3adb2749345ef81a5d111cb792f0f1643"),
        ):
            self.assertIn(f"sha256={digest}", lock, name)
            path = ROOT / "corresponding-source" / name
            if path.is_file() and name != "msys2-runtime-3.6.10-6.src.tar.zst":
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, name)

    def test_scripts_exist_are_executable_and_lock_check_is_present(self):
        for name in ("build-windows-tools.sh", "build-windows-driver.sh", "fetch-windows-sources.sh"):
            path = ROOT / "build" / name
            self.assertTrue(path.is_file(), name)
            self.assertTrue(os.access(path, os.X_OK), name)
            subprocess.run(["bash", "-n", str(path)], check=True)
        tools = (ROOT / "build/build-windows-tools.sh").read_text()
        self.assertIn("windows-build.lock", tools)
        self.assertIn("--require-hashes", (ROOT / "build/build-windows.ps1").read_text())

    def test_fetch_source_verify_rejects_mismatched_asset(self):
        with tempfile.TemporaryDirectory(prefix="diskos-winsrc-") as tmp:
            path = Path(tmp) / "msys2-runtime-3.6.10-6.src.tar.zst"
            path.write_bytes(b"not the pinned archive")
            Path(str(path) + ".sig").write_bytes(b"not a signature")
            result = subprocess.run(
                ["bash", str(ROOT / "build/fetch-windows-sources.sh"), "--verify", tmp],
                capture_output=True, text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("SHA256", result.stderr)


class LicenceAgreementTests(unittest.TestCase):
    def test_root_and_installer_headers_are_gpl3_or_later(self):
        license_text = (ROOT / "LICENSE").read_text()
        self.assertIn("GNU GENERAL PUBLIC LICENSE", license_text)
        self.assertIn("Version 3, 29 June 2007", license_text)
        for path in sorted((ROOT / "diskos_installer").glob("*.py")):
            text = path.read_text()
            self.assertIn("SPDX-License-Identifier: GPL-3.0-or-later", text[:300], path.name)
        self.assertTrue((ROOT / "licenses/GPL-3.0.txt").is_file())
        self.assertTrue((ROOT / "licenses/MIT-diskos-pre-native-windows.txt").is_file())

    def test_no_retired_virtualization_strings_in_installer_code(self):
        for path in sorted((ROOT / "diskos_installer").glob("*.py")):
            text = path.read_text().lower()
            self.assertNotIn("ws" + "l", text, path.name)
            self.assertNotIn("usbi" + "pd", text, path.name)

    def test_project_licence_statements_agree(self):
        readme = (ROOT / "README.md").read_text()
        notice = (ROOT / "NOTICE.md").read_text()
        contributing = (ROOT / "CONTRIBUTING.md").read_text()
        lic_readme = (ROOT / "licenses/README.md").read_text()
        for name, text in (("README.md", readme), ("NOTICE.md", notice),
                           ("CONTRIBUTING.md", contributing), ("licenses/README.md", lic_readme)):
            self.assertRegex(text, r"GPL[- ]3\.0-or-later|GNU GPL v3\.0 or later", name)
            self.assertIn("MIT", text, name)       # prior-release history is preserved
        self.assertNotIn("Installer, scripts and docs: **MIT**", readme)
        self.assertNotIn("everything else is **MIT**", contributing)
        self.assertNotIn("installer/tooling license: **MIT**", notice)
        self.assertNotIn("**Python installer, build scripts, and docs** are licensed **MIT**", lic_readme)


if __name__ == "__main__":
    unittest.main()
