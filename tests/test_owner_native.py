# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""Native (no shell) owner keys/signing path used on Windows, checked with real crypto when present."""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from diskos_installer import owner


def _have_native_crypto():
    try:
        owner._native_crypto()
        return True
    except RuntimeError:
        return False


@unittest.skipUnless(_have_native_crypto(), "pycryptodome not installed")
class NativeOwnerTests(unittest.TestCase):
    def test_make_keys_and_sign_update_verify_with_openssl(self):
        if not shutil.which("openssl"):
            self.skipTest("openssl CLI not available to cross-check signatures")
        with tempfile.TemporaryDirectory(prefix="diskos-owner-native-") as tmp:
            keys = os.path.join(tmp, "keys")
            out = os.path.join(tmp, "diskos-update")
            logs = []
            with mock.patch.object(owner, "_use_shell", return_value=False):
                owner.make_keys(keys, logs.append)
                self.assertEqual(owner.keys_status(keys), (True, True, []))
                ui = os.path.join(tmp, "mq_ui")
                real = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "payload", "mq_ui")
                shutil.copyfile(real, ui)
                owner.sign_update(ui, keys, out, logs.append)
                self.assertEqual(sorted(os.listdir(out)), sorted(owner.UPDATE_FILES))
                # A second signing must have a strictly later epoch.
                first = open(os.path.join(out, "update.manifest")).read()
                owner.sign_update(ui, keys, out, logs.append)
                second = open(os.path.join(out, "update.manifest")).read()
                self.assertNotEqual(first, second)
            # Cross-check the whole chain with the shipped POSIX/openssl verifier.
            root_pub = os.path.join(keys, "diskos-root.pub.pem")
            shutil.copyfile(root_pub, os.path.join(tmp, "root.pub.pem"))
            verifier = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                    "payload", "diskos-verify.sh")
            import subprocess
            result = subprocess.run(["sh", verifier, root_pub, "1", "1", out, os.path.join(out, "mq_ui")],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
