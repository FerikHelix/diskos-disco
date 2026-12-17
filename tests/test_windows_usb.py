# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""Windows SetupAPI inventory, WinUSB setup helper and diagnostic contracts (mocked)."""
import json
import platform
import struct
import subprocess
import unittest
from unittest import mock

from diskos_installer import platform_probe, windows_usb as usb


def row(instance=r"USB\VID_A108&PID_EAEF\DISC", problem=0, service="WINUSB",
        inf="winusb.inf", provider="Microsoft", location_paths=None):
    return dict(instance_id=instance, problem_code=problem, service=service,
                inf=inf, provider=provider,
                location_paths=["PCIROOT(0)#USBROOT(0)#USB(1)"] if location_paths is None else location_paths)


def helper_output(status="installed", reason="none", error=0,
                  installed=True, reboot=False, rc=0):
    data = dict(schema=1, status=status, reason=reason, error=error,
                installed=installed, reboot_required=reboot)
    return subprocess.CompletedProcess(["bind_winusb.exe"], rc, json.dumps(data) + "\n")


class InventoryStateTests(unittest.TestCase):
    def inventory(self, present, phantom=()):
        api = mock.Mock()
        api.devices.side_effect = [list(present) + list(phantom), list(present)]
        result = usb.inventory(api)
        self.assertEqual(api.devices.call_args_list, [mock.call(False), mock.call(True)])
        return result

    def test_absent_phantom_and_wrong_ids(self):
        for rows, state in (([], "absent"), ([row()], "phantom"),
                            ([row(r"USB\VID_A108&PID_EAEF&MI_00\OTHER")], "absent"),
                            ([row(r"USB\VID_A108&PID_EAE0\OTHER")], "absent")):
            result = self.inventory([], rows)
            self.assertEqual((result["state"], result["count"]), (state, 0))
            with self.assertRaises(usb.PreflightError) as caught:
                usb.require_target(result)
            self.assertEqual(caught.exception.code, "E110")

    def test_driver_present_ambiguous_and_winusb_states(self):
        target = row()
        result = self.inventory([target], [row(r"USB\VID_A108&PID_EAEF\OLD")])
        self.assertEqual(result["state"], "winusb")
        self.assertEqual(usb.require_target(result), target)
        for problem, service in ((28, None), (0, "usbser"), (10, "WINUSB")):
            result = self.inventory([row(problem=problem, service=service)])
            with self.assertRaises(usb.PreflightError) as caught:
                usb.require_target(result)
            self.assertEqual(caught.exception.code, "E114")
            self.assertIn(str(problem), caught.exception.message)
            self.assertIn("WinUSB", caught.exception.action)
        result = self.inventory([target, row(r"USB\VID_A108&PID_EAEF\SECOND")])
        self.assertEqual(result["state"], "ambiguous")
        with self.assertRaises(usb.PreflightError) as caught:
            usb.require_target(result)
        self.assertEqual(caught.exception.code, "E111")

    def test_driver_description_handles_disconnected_states(self):
        for state, phrase in (("absent", "No Disc"), ("phantom", "disconnected"),
                              ("ambiguous", "More than one")):
            text = usb.driver_description({"state": state, "count": 0, "present": [], "phantom": []})
            self.assertIn(phrase, text)
        text = usb.driver_description({"state": "driver", "count": 1,
                                       "present": [row(problem=28, service=None, inf=None, provider=None)],
                                       "phantom": []})
        self.assertIn("service=none", text)
        self.assertIn("problem code=28", text)


class WindowsProbeTests(unittest.TestCase):
    def test_probe_uses_setupapi_not_pyusb_lsusb_or_wls(self):
        with mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")), \
                mock.patch.object(usb, "inventory",
                                  return_value={"state": "driver", "count": 1, "present": [row(problem=28)], "phantom": []}), \
                mock.patch.object(platform_probe, "_maskrom_count_pyusb", side_effect=AssertionError), \
                mock.patch.object(platform_probe, "_maskrom_count_lsusb", side_effect=AssertionError), \
                mock.patch.object(subprocess, "run", side_effect=AssertionError("external tool used")):
            self.assertEqual(platform_probe.maskrom_count(), 1)
        with mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")), \
                mock.patch.object(usb, "inventory", side_effect=OSError("enumeration failed")):
            self.assertEqual(platform_probe.maskrom_count(), -1)

    def test_maskrom_access_uses_driver_inventory_only(self):
        with mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")), \
                mock.patch.object(usb, "driver_inventory",
                                  return_value={"state": "driver", "count": 1, "present": [row(problem=28)], "phantom": []}):
            self.assertEqual(platform_probe.maskrom_access()[0], "denied")
        with mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")), \
                mock.patch.object(usb, "driver_inventory",
                                  return_value={"state": "winusb", "count": 1, "present": [row()], "phantom": []}):
            access, detail = platform_probe.maskrom_access()
            self.assertEqual(access, "unknown")
            self.assertIn("WinUSB", detail)
        with mock.patch.object(platform_probe, "host", return_value=("windows", "x86_64")), \
                mock.patch.object(usb, "driver_inventory", side_effect=usb.PreflightError("bad", code="E126")):
            self.assertEqual(platform_probe.maskrom_access()[0], "unknown")


class DiagnosticTests(unittest.TestCase):
    def test_raw_diagnostic_and_opened_identity_contract(self):
        good = dict(schema=1, status="raw", count=1, error=0, length=5, hex="5832303030",
                    instance_id=r"USB\VID_A108&PID_EAEF\6&21FC78A&0&1")
        runner = mock.Mock(return_value=subprocess.CompletedProcess([], 0, json.dumps(good)))
        self.assertEqual(usb.diagnostic("usbboot.exe", runner, require_identity=True), good)
        self.assertEqual(runner.call_args.args[0], ["usbboot.exe", "--native-diagnostic"])
        self.assertEqual(runner.call_args.kwargs["timeout"], 15)
        for update in ({"length": 8}, {"hex": "zz"}, {"length": True}, {"schema": 2},
                       {"status": "claim", "error": -6}, {"status": "open", "error": -3},
                       {"count": 2}, {"error": -1}):
            runner.return_value = subprocess.CompletedProcess([], 0, json.dumps(good | update))
            with self.subTest(update=update), self.assertRaises(ValueError):
                usb.diagnostic("usbboot.exe", runner)
        runner.return_value = subprocess.CompletedProcess([], 1, json.dumps(good))
        with self.assertRaises(ValueError):
            usb.diagnostic("usbboot.exe", runner)
        runner.return_value = subprocess.CompletedProcess([], 0, "not JSON")
        with self.assertRaises(ValueError):
            usb.diagnostic("usbboot.exe", runner)

    def test_identity_is_required_and_validated_on_windows(self):
        good = dict(schema=1, status="raw", count=1, error=0, length=5, hex="5832303030",
                    instance_id=r"USB\VID_A108&PID_EAEF\6&21FC78A&0&1")
        legacy = {k: v for k, v in good.items() if k != "instance_id"}
        runner = mock.Mock(return_value=subprocess.CompletedProcess([], 0, json.dumps(legacy)))
        self.assertEqual(usb.diagnostic("usbboot", runner), legacy)
        with self.assertRaises(ValueError):
            usb.diagnostic("usbboot", runner, require_identity=True)
        for value in ("", True, 1, "USB", r"USB\VID_A108&PID_EAEF\DISC\n",
                      r"USB\VID_A108&PID_EAE0\DISC", r"USB\VID_A108&PID_EAEF\\x" + "A" * 201):
            runner.return_value = subprocess.CompletedProcess([], 0, json.dumps(good | {"instance_id": value}))
            with self.subTest(value=value), self.assertRaises(ValueError):
                usb.diagnostic("usbboot", runner, require_identity=True)

    def test_duplicate_keys_and_extra_output_are_refused(self):
        line = json.dumps(dict(schema=1, status="raw", count=1, error=0, length=0, hex="",
                               instance_id=r"USB\VID_A108&PID_EAEF\DISC"))
        for text in (line[:-1] + ', "error": 0}',
                     line + "\n" + line, line + "\nnoise", " " * 16384 + line):
            runner = mock.Mock(return_value=subprocess.CompletedProcess([], 0, text))
            with self.subTest(text=text[:80]), self.assertRaises(ValueError):
                usb.diagnostic("usbboot", runner, require_identity=True)


class DriverSetupTests(unittest.TestCase):
    def test_known_driver_and_helper_result(self):
        self.assertTrue(usb._known_driver(row(problem=28, service=None, inf=None, provider=None)))
        self.assertTrue(usb._known_driver(row()))
        self.assertFalse(usb._known_driver(row(service="usbser")))
        self.assertFalse(usb._known_driver(row(problem=10)))
        self.assertEqual(usb._helper_result(helper_output())["status"], "installed")
        self.assertTrue(usb._helper_result(helper_output(
            "reboot_required", installed=True, reboot=True))["reboot_required"])
        bad = subprocess.CompletedProcess([], 0, json.dumps(dict(schema=1, status="installed", reason="none",
                                                                 error=0, installed=False,
                                                                 reboot_required=False)))
        with self.assertRaises(usb.PreflightError) as caught:
            usb._helper_result(bad)
        self.assertEqual(caught.exception.code, "E126")

    def _setup_mocks(self, probe_results):
        stack = []
        def patch(obj, name, **kw):
            p = mock.patch.object(obj, name, **kw)
            p.start(); stack.append(p)
            return p
        patch(usb.sys, "platform", new="win32")
        patch(platform_probe, "host", return_value=("windows", "x86_64"))
        patch(platform_probe, "windows_native_runtime", return_value=True)
        patch(usb, "driver_inventory", side_effect=probe_results)
        patch(usb.bundle, "native", side_effect=lambda name: "C:\\bundle\\" + name + ".exe")
        patch(usb.bundle, "verify_windows_driver_bundle")
        patch(usb.bundle, "verify_windows_flash_bundle")
        patch(usb.bundle, "native_env", return_value={"PATH": "C:\\bundle"})
        patch(usb, "_elevated_helper", return_value=helper_output())
        good = json.dumps(dict(schema=1, status="raw", count=1, error=0, length=5, hex="5832303030",
                               instance_id=row()["instance_id"]))
        patch(usb.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, good))
        self.addCleanup(lambda: [p.stop() for p in reversed(stack)])
        return usb.driver_inventory, usb._elevated_helper

    def test_unbound_driver_is_bound_then_access_is_checked(self):
        inv = lambda bound=False: {"state": "winusb" if bound else "driver", "count": 1,
                                    "present": [row() if bound else row(problem=28, service=None, inf=None, provider=None)],
                                    "phantom": []}
        _, elevate = self._setup_mocks([inv(), inv(True), inv(True), inv(True)])
        report, confirm = mock.Mock(), mock.Mock(return_value=True)
        result = usb.setup_driver(report, confirm)
        self.assertIn("No flash has started", result["message"])
        confirm.assert_called_once()
        elevate.assert_called_once_with("C:\\bundle\\bind_winusb.exe")
        usb.subprocess.run.assert_called_once()
        self.assertEqual(usb.subprocess.run.call_args.args[0], ["C:\\bundle\\usbboot.exe", "--native-diagnostic"])
        self.assertEqual(usb.subprocess.run.call_args.kwargs["env"], {"PATH": "C:\\bundle"})
        self.assertIn("service=none", report.call_args_list[0].args[0])

    def test_already_bound_skips_elevation_and_cancel_aborts(self):
        inv = {"state": "winusb", "count": 1, "present": [row()], "phantom": []}
        _, elevate = self._setup_mocks([inv, inv, inv])
        result = usb.setup_driver(mock.Mock(), mock.Mock())
        self.assertIn("succeeded", result["message"])
        elevate.assert_not_called()
        inv_bad = {"state": "driver", "count": 1,
                   "present": [row(problem=28, service=None, inf=None, provider=None)], "phantom": []}
        self._setup_mocks([inv_bad])
        result = usb.setup_driver(mock.Mock(), mock.Mock(return_value=False))
        self.assertTrue(result["aborted"])

    def test_unfamiliar_driver_and_cancelled_uac_codes(self):
        inv = {"state": "driver", "count": 1,
               "present": [row(problem=28, service="usbser", inf=None, provider=None)], "phantom": []}
        self._setup_mocks([inv])
        with self.assertRaises(usb.PreflightError) as caught:
            usb.setup_driver(mock.Mock(), mock.Mock(return_value=True))
        self.assertEqual(caught.exception.code, "E127")
        inv = {"state": "driver", "count": 1,
               "present": [row(problem=28, service=None, inf=None, provider=None)], "phantom": []}
        _, elevate = self._setup_mocks([inv])
        err = OSError("cancelled"); err.winerror = 1223
        elevate.side_effect = err
        with self.assertRaises(usb.PreflightError) as caught:
            usb.setup_driver(mock.Mock(), mock.Mock(return_value=True))
        self.assertEqual(caught.exception.code, "E118")


if __name__ == "__main__":
    unittest.main()
