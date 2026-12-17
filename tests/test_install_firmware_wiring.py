"""Service/CLI/GUI wiring for automatic official firmware acquisition."""
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest import mock

from diskos_installer import __main__ as cli
from diskos_installer import app, firmware_catalogue, firmware_fetch, service, state


class Rep:
    def __init__(self):
        self.lines = []

    def phase(self, name, destructive=False):
        self.lines.append(("phase", name))

    def status(self, message):
        self.lines.append(("status", message))

    def log(self, line):
        self.lines.append(("log", line))

    def progress(self, completed, total):
        self.lines.append(("progress", completed, total))

    def warning(self, message):
        self.lines.append(("warning", message))

    def ok(self, message):
        self.lines.append(("ok", message))

    def error(self, message):
        self.lines.append(("error", message))


class ServiceWiringTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="diskos-wire-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        p = mock.patch.dict(os.environ,
                            DISKOS_INSTALLER_HOME=str(self.root / "state"), clear=False)
        p.start()
        self.addCleanup(p.stop)
        self.ui = self.root / "mq_ui"
        self.ui.write_bytes(b"ui")

    def test_install_without_local_firmware_acquisition_is_used(self):
        acquired = str(self.root / "cache" / "official.zip")
        rep = Rep()
        with mock.patch.object(service.firmware_fetch, "acquire",
                               return_value=acquired) as acquire, \
                mock.patch.object(service.imagebuild, "extract_stock_rootfs") as extract, \
                mock.patch.object(service.imagebuild, "validate_stock_rootfs", return_value="240"), \
                mock.patch.object(service.imagebuild, "require_installable") as require, \
                mock.patch.object(service.imagebuild, "build_image") as build, \
                mock.patch.object(service.imagebuild, "resolve_ota_config", return_value=None), \
                mock.patch.object(service.flasher, "preflight") as preflight:
            result = service.do_install(
                {"ui_binary": str(self.ui), "variant": "public", "firmware_version": "240",
                 "cancel_event": "cancel-token"},
                rep, lambda summary: False,
            )
        self.assertTrue(result.get("aborted"))
        acquire.assert_called_once_with("240", rep=rep, run_lock=None, cancel="cancel-token")
        extract.assert_called_once()
        self.assertEqual(extract.call_args[0][0], acquired)
        self.assertEqual(extract.call_args[0][1], str(self.root / "state" / "build" / "stock_rootfs.squashfs"))
        require.assert_called_once_with("240")
        build.assert_called_once()
        preflight.assert_called_once()

    def test_local_firmware_still_works_without_download(self):
        local = str(self.root / "local.zip")
        report = Rep()
        with mock.patch.object(service.firmware_fetch, "acquire") as acquire, \
                mock.patch.object(service.imagebuild, "extract_stock_rootfs") as extract, \
                mock.patch.object(service.imagebuild, "validate_stock_rootfs", return_value="257"), \
                mock.patch.object(service.imagebuild, "require_installable"), \
                mock.patch.object(service.imagebuild, "build_image"), \
                mock.patch.object(service.imagebuild, "resolve_ota_config", return_value=None), \
                mock.patch.object(service.flasher, "preflight"):
            result = service.do_install(
                {"ui_binary": str(self.ui), "firmware": local, "firmware_version": "257"},
                report, lambda summary: False,
            )
        self.assertTrue(result.get("aborted"))
        acquire.assert_not_called()
        self.assertEqual(extract.call_args[0][0], local)

    def test_restore_without_backup_or_local_zip_acquires(self):
        acquired = str(self.root / "cache" / "restore.zip")
        report = Rep()
        with mock.patch.object(service.firmware_fetch, "acquire",
                               return_value=acquired) as acquire, \
                mock.patch.object(service.imagebuild, "extract_stock_rootfs") as extract, \
                mock.patch.object(service.imagebuild, "validate_stock_rootfs", return_value="240"), \
                mock.patch.object(service, "_stage_stock", return_value="g0001"), \
                mock.patch.object(service.state, "generation_paths",
                                  return_value=(str(self.root / "stock.bin"),
                                                str(self.root / "stock.sha256"),
                                                str(self.root / "stock.json"))), \
                mock.patch.object(service, "_settle") as settle, \
                mock.patch.object(service.flasher, "preflight"):
            result = service.do_restore(
                {"firmware_version": "240", "cancel_event": "cancel-token"},
                report, lambda summary: False,
            )
        self.assertTrue(result.get("aborted"))
        acquire.assert_called_once_with("240", rep=report, run_lock=None, cancel="cancel-token")
        self.assertEqual(extract.call_args[0][0], acquired)
        settle.assert_called_once()

    def test_restore_with_damaged_pointer_stays_fail_closed(self):
        report = Rep()
        with mock.patch.object(service.state, "pointer_status",
                               return_value=("damaged", "bad pointer")), \
                mock.patch.object(service.firmware_fetch, "acquire") as acquire:
            with self.assertRaises(service.flasher.FlashError) as caught:
                service.do_restore({}, report, lambda summary: False)
        self.assertEqual(caught.exception.code, "E145")
        acquire.assert_not_called()


class CliWiringTests(unittest.TestCase):
    def test_install_parser_defaults_and_version_forms(self):
        p = cli.build_parser()
        a = p.parse_args(["install"])
        self.assertIsNone(a.firmware)
        self.assertEqual(a.firmware_version, "257")
        self.assertEqual(p.parse_args(["install", "--firmware-version", "V2.40"]).firmware_version, "240")
        self.assertEqual(p.parse_args(["install", "--firmware-version", "209"]).firmware_version, "209")
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            p.parse_args(["install", "--firmware-version", "999"])
        r = p.parse_args(["restore-stock"])
        self.assertEqual(r.firmware_version, "257")
        self.assertIsNone(r.firmware)

    def test_help_describes_automatic_download_and_versions(self):
        p = cli.build_parser()
        sub = next(a for a in p._actions if getattr(a, "choices", None)
                   and isinstance(a.choices, dict))
        install_help = " ".join(sub.choices["install"].format_help().split())
        restore_help = sub.choices["restore-stock"].format_help()
        self.assertIn("--firmware-version", install_help)
        self.assertIn("downloaded and verified when omitted", install_help)
        self.assertIn("--firmware-version", restore_help)
        self.assertNotIn("need --firmware", install_help)

    def test_cli_install_without_firmware_reaches_service(self):
        p = cli.build_parser()
        args = p.parse_args(["install", "-y"])
        captured = {}

        def fake_do_install(params, rep, confirm):
            captured.update(params)
            return {"ok": True}

        with mock.patch.object(cli.platform_probe, "is_supported", return_value=True), \
                mock.patch.object(cli.service, "do_install", side_effect=fake_do_install):
            rc = cli.cmd_install(args)
        self.assertEqual(rc, 0)
        self.assertIsNone(captured["firmware"])
        self.assertEqual(captured["firmware_version"], "257")

    def test_cli_restore_passes_version(self):
        args = cli.build_parser().parse_args(["restore-stock", "--firmware-version", "228"])
        with mock.patch.object(cli.service, "do_restore", return_value={"ok": True}) as restore:
            rc = cli.cmd_restore_stock(args)
        self.assertEqual(rc, 0)
        params = restore.call_args[0][0]
        self.assertIsNone(params["firmware"])
        self.assertEqual(params["firmware_version"], "228")

    def test_helper_mode_dispatches_before_argparse(self):
        with mock.patch.object(cli.firmware_fetch, "helper_main", return_value=0) as helper:
            rc = cli.main([firmware_fetch.MODE])
        self.assertEqual(rc, 0)
        helper.assert_called_once_with([firmware_fetch.MODE])


class FakeVar:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class GuiWiringTests(unittest.TestCase):
    def _app(self):
        app_obj = app.App.__new__(app.App)
        app_obj.cancel_event = threading.Event()
        app_obj.cancel_btn = None
        app_obj.fw_version = FakeVar(app.App._fw_label(firmware_catalogue.DEFAULT_VERSION))
        app_obj.rs_fw_version = FakeVar(app.App._fw_label("240"))
        app_obj.keys_new = FakeVar(False)
        app_obj.keys_dir = "/keys"
        app_obj.ui_builtin = FakeVar(True)
        app_obj.ui_file = None
        app_obj._builtin_version = lambda: "v3.7.3"
        app_obj._ui_binary = lambda builtin, path: "/ui/mq_ui"
        app_obj.reporter = object()
        app_obj._worker_confirm = lambda summary: False
        return app_obj

    def test_version_labels_and_selection(self):
        obj = app.App.__new__(app.App)
        values = app.App._fw_values(obj)
        self.assertTrue(values[0].startswith("FiiO V2.57"))
        self.assertEqual(app.App._selected_version(obj, FakeVar(values[0])), "257")
        self.assertEqual(app.App._selected_version(obj, FakeVar("FiiO V2.40 (240)")), "240")
        self.assertEqual(app.App._selected_version(obj, FakeVar("unknown")), "257")

    def test_install_confirms_auto_download_and_passes_version_cancel(self):
        obj = self._app()
        obj.fw = None
        asked = {}
        obj._ask = lambda title, text, yes, ack=None: asked.update(title=title, text=text) or True
        called = {}

        def fake_start(title, fn):
            obj.started_title = title
            return fn()

        obj._start = fake_start
        with mock.patch.object(app.service, "do_install", side_effect=lambda p, r, c: called.update(p=p) or {"ok": True}):
            obj.do_install()
        self.assertIn("downloaded and verified automatically", asked["text"])

        called.clear()
        with mock.patch.object(app.service, "do_install", side_effect=lambda p, r, c: called.update(p=p) or {"ok": True}):
            obj.do_install()
        self.assertIsNone(called["p"]["firmware"])
        self.assertEqual(called["p"]["firmware_version"], "257")
        self.assertIs(called["p"]["cancel_event"], obj.cancel_event)

    def test_restore_passes_version_and_can_cancel(self):
        obj = self._app()
        obj.restore_fw = None
        obj._ask = lambda *a, **k: True
        called = {}

        def fake_start(title, fn):
            return fn()

        obj._start = fake_start
        with mock.patch.object(app.state, "stock_image_exists", return_value=False), \
                mock.patch.object(app.service, "do_restore",
                                  side_effect=lambda p, r, c: called.update(p=p) or {"ok": True}):
            obj.do_restore()
        self.assertIsNone(called["p"]["firmware"])
        self.assertEqual(called["p"]["firmware_version"], "240")
        self.assertIs(called["p"]["cancel_event"], obj.cancel_event)

    def test_cancel_button_sets_event(self):
        obj = self._app()
        obj.cancel_event = threading.Event()

        class Btn:
            def __init__(self):
                self.enabled = True

            def set(self, enabled=None, text=None):
                self.enabled = enabled

        obj.cancel_btn = Btn()
        obj._status = lambda text, kind="muted": setattr(obj, "status_text", text)
        obj._cancel_download()
        self.assertTrue(obj.cancel_event.is_set())
        self.assertFalse(obj.cancel_btn.enabled)
        self.assertIn("Cancelling", obj.status_text)


if __name__ == "__main__":
    unittest.main()
