# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""diskOS installer CLI.

Commands:
  doctor         Report host, bundled tools, device presence, and saved state.
  install        Build a diskOS image from YOUR stock firmware and flash it.
  restore-stock  Deactivate diskOS: reflash your saved stock-rootfs image (leaves /usr/data files).
  remove         Delete everything this tool created (its full uninstall footprint).

Design: the whole tool is Python; the bricking-sensitive steps delegate to bundled
proven native binaries. Nothing is installed system-wide on Linux/macOS.
"""

import argparse
import ctypes
import os
import sys
import tempfile

try:
    import fcntl
except ImportError:  # Windows: named mutex lock below
    fcntl = None

from diskos_installer import (__version__, bundle, errors, firmware_catalogue,
                              firmware_fetch, flasher, imagebuild, platform_probe,
                              service, state, ui)
from diskos_installer.reporter import CLIReporter


# --- single-run lock so two installers can't touch the ONE physical device at once. It must be
# SHARED across all users on the host (a GUI as your user and a CLI under sudo must not both flash),
# so it lives at a FIXED /tmp path - NOT per-user. Advisory flock (auto-released on death -> no
# stale-lock hazard). Opened READ-ONLY so any user can take the flock on a 0644 file, and O_NOFOLLOW
# so a planted symlink can't redirect the open (we bail instead of following it). ---
class _Lock:
    """Single-install run lock shared across users on the host.

    POSIX: advisory flock on a fixed /tmp path (auto-released on death).
    Windows: a Global\\ named mutex (auto-released when the process exits).
    """

    def __init__(self, windows=None, api=None):
        self.path = "/tmp/diskos-installer.lock"
        self.windows = (os.name == "nt") if windows is None else bool(windows)
        self._api = api
        self.fd = None
        self.mutex = None

    def __enter__(self):
        if self.windows:
            return self._enter_windows()
        if fcntl is None:
            raise SystemExit(ui.red("run lock unavailable: no POSIX file locking on this host"))
        import stat as _stat
        flags = os.O_CREAT | os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
        try:
            self.fd = os.open(self.path, flags, 0o644)
        except OSError as e:
            raise SystemExit(ui.red(
                f"could not open the run-lock at {self.path} ({e}). If it exists as a symlink, "
                "remove it and retry."))
        # A planted symlink is refused by O_NOFOLLOW above; also refuse a non-regular file.
        if not _stat.S_ISREG(os.fstat(self.fd).st_mode):
            os.close(self.fd); self.fd = None
            raise SystemExit(ui.red(f"run-lock {self.path} is not a regular file - refusing."))
        try:
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(self.fd)
            self.fd = None
            raise SystemExit(ui.red(
                "another diskOS installer is already running. Close it and retry "
                "(only one may touch the device at a time)."))
        return self

    def _enter_windows(self):
        from ctypes import wintypes as w
        api = self._api
        if api is None:
            win_dll = getattr(ctypes, "WinDLL", None)
            if win_dll is None:
                raise SystemExit(ui.red("Windows run lock unavailable on this host"))
            api = win_dll("kernel32", use_last_error=True)
            api.CreateMutexExW.argtypes = [ctypes.c_void_p, w.LPCWSTR, w.DWORD, w.DWORD]
            api.CreateMutexExW.restype = w.HANDLE
            api.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
            api.WaitForSingleObject.restype = w.DWORD
            api.ReleaseMutex.argtypes = [w.HANDLE]
            api.ReleaseMutex.restype = w.BOOL
            api.CloseHandle.argtypes = [w.HANDLE]
            api.CloseHandle.restype = w.BOOL
        self._api = api
        # MUTEX_MODIFY_STATE | SYNCHRONIZE allows WaitForSingleObject and ReleaseMutex.
        self.mutex = api.CreateMutexExW(None, "Global\\diskos-installer", 0, 0x100001)
        if not self.mutex:
            raise SystemExit(ui.red("could not create the diskOS installer run lock."))
        result = api.WaitForSingleObject(self.mutex, 0)
        if result in (0, 0x80):              # WAIT_OBJECT_0 or WAIT_ABANDONED
            return self
        api.CloseHandle(self.mutex)
        self.mutex = None
        if result == 0x102:                   # WAIT_TIMEOUT: another process holds it
            raise SystemExit(ui.red(
                "another diskOS installer is already running. Close it and retry "
                "(only one may touch the device at a time)."))
        raise SystemExit(ui.red("could not acquire the diskOS installer run lock."))

    def __exit__(self, *exc):
        if self.windows:
            if self.mutex and self._api is not None:
                try:
                    self._api.ReleaseMutex(self.mutex)
                except Exception:
                    pass
                try:
                    self._api.CloseHandle(self.mutex)
                except Exception:
                    pass
            self.mutex = None
            return False
        try:
            if self.fd is not None:
                fcntl.flock(self.fd, fcntl.LOCK_UN)
                os.close(self.fd)
        except OSError:
            pass
        return False


def _set_phase(st, phase):
    st["phase"] = phase
    state.save(st)


def cmd_doctor(args):
    ui.step("diskOS installer - doctor")
    o, a = platform_probe.host()
    dname = platform_probe.distro_name()
    host_desc = f"{o}-{a}" + (f" ({dname})" if dname else "")
    ui.info(f"version    : {__version__}")
    ui.info(f"host       : {host_desc} ({'supported' if platform_probe.is_supported() else 'UNSUPPORTED'})")
    ui.info(f"state dir  : {state.state_dir()}")

    def _tool_ok(path, need_exec):
        try:
            return (os.path.isfile(path) and os.access(path, os.R_OK)
                    and (not need_exec or os.access(path, os.X_OK)))
        except OSError:
            return False

    ui.info("native tools and device files:")
    all_ok = True
    for name in ("usbboot", "mksquashfs", "unsquashfs", "my_write6_dram.bin", "disc_spl_lpddr3.bin"):
        p = bundle.native(name, required=False)
        need_exec = not name.endswith(".bin")
        ok = bool(p) and _tool_ok(p, need_exec)
        if ok:
            ui.ok(f"  {name}: {p} ({'bundled' if bundle.is_vendored(p) else 'system'})")
        elif p:
            ui.err(f"  {name}: BROKEN ({p}) - not a readable{'/executable' if need_exec else ''} file")
        else:
            ui.err(f"  {name}: MISSING")
        all_ok = all_ok and ok
    # squashfs tools may be bundled OR system copies - prove the actual pair can pack+extract LZO.
    mksq = bundle.native("mksquashfs", required=False)
    unsq = bundle.native("unsquashfs", required=False)
    if mksq and unsq:
        try:
            imagebuild.check_squashfs_tools(mksq, unsq)
            ui.ok("  squashfs LZO pack/extract check: OK")
        except Exception as e:
            ui.err(f"  squashfs LZO pack/extract check: FAILED - {e}")
            all_ok = False
    for name in ("mq_ui", "S97diskos_install", "S99usbserial", "diskos-debug.sh", "dropbearmulti"):
        p = bundle.data(name, required=False)
        (ui.ok if p else ui.err)(f"  {name}: {p or 'MISSING'}")
        all_ok = all_ok and bool(p)   # payload files are required to build a flashable image

    n = platform_probe.maskrom_count()
    if n < 0:
        ui.warn("device: cannot enumerate USB (Windows SetupAPI or pyusb/lsusb unavailable)")
    elif n == 0:
        ui.info("device: none in mask-ROM mode (normal unless you're about to flash)")
    else:
        (ui.ok if n == 1 else ui.warn)(f"device: {n} in mask-ROM mode")
        if o == "windows":
            from diskos_installer import windows_usb
            try:
                inv = windows_usb.driver_inventory()
                ui.info("device: " + windows_usb.driver_description(inv))
                windows_usb.require_target(inv)
                ui.ok("device: WinUSB is bound (open/claim/control is verified before flashing)")
            except errors.PreflightError as e:
                ui.err(f"device: {e}")
                all_ok = False
        else:
            access, where = platform_probe.maskrom_access()   # usbboot must be able to OPEN it, not just see it (#10)
            if access == "ok":
                ui.ok(f"device: can be opened by this user ({where})")
            elif access == "denied":
                ui.err(f"device: this user cannot open it ({where}) - USB permissions")
                ui.err(f"  fix: {platform_probe.USB_ACCESS_FIX}")
                all_ok = False
            else:
                ui.info(f"device: open check skipped ({where})")

    try:
        ui.info("OTA state for an image built now: " + imagebuild.describe_ota(imagebuild.resolve_ota_config())
                + "  [--no-ota forces OFF; --ota-key PATH uses your own key]")
    except errors.DiskOSError as e:
        ui.err(f"OTA key configured but unusable: {e}")
        all_ok = False

    st = state.load()
    if st.get("installed"):
        ui.info(f"diskOS installed via this tool: yes (variant={st.get('variant')}, at {st.get('installed_at')})")
    else:
        ui.info("diskOS installed via this tool: no record")
    ui.info(f"saved bone-stock image (for restore): {'yes' if state.have_stock_image() else 'no'}")
    return 0 if all_ok else 1


def _cli_confirm(yes):
    """Build a service `confirm` callback for the CLI (prints the summary, then
    y/N - or auto-yes with --yes)."""
    def confirm(summary):
        ui.step("Ready - please confirm")
        for k in ("action", "variant", "image", "ota", "duration", "consequence", "requires"):
            if summary.get(k):
                ui.info(f"  {k}: {summary[k]}")
        if yes:
            return True
        return ui.confirm("Proceed?", default=False)
    return confirm


def cmd_install(args):
    if not platform_probe.is_supported():
        ui.err(f"[E101] unsupported host {platform_probe.host_tag()} - needs Linux, macOS or Windows 11 x64")
        return 2
    params = {"firmware": args.firmware, "stock": args.stock,
              "firmware_version": args.firmware_version,
              "ui_binary": args.ui, "variant": args.variant,
              "ota_rootpub": args.ota_key, "no_ota": args.no_ota}
    r = service.do_install(params, CLIReporter(), _cli_confirm(args.yes))
    if r.get("ok"):
        ui.info("Reboot the device and diskOS installs itself automatically on first boot.")
        ui.info("To deactivate diskOS later (reflash your saved stock rootfs):  diskos-installer restore-stock")
        return 0
    return 3 if r.get("aborted") else 1


def cmd_restore_stock(args):
    r = service.do_restore({"firmware": args.firmware,
                            "firmware_version": args.firmware_version},
                           CLIReporter(), _cli_confirm(args.yes))
    return 0 if r.get("ok") else (3 if r.get("aborted") else 1)


def cmd_remove(args):
    def confirm(summary):
        ui.warn(summary.get("consequence", ""))
        return args.yes or ui.confirm("Delete the installer's files anyway?", default=False)
    r = service.do_remove({"force": args.force}, CLIReporter(), confirm)
    if r.get("ok"):
        if getattr(sys, "frozen", False):
            ui.info(f"To finish: delete this executable ({sys.executable}).")
        else:
            ui.info(f"To finish: delete the installer folder ({bundle.resource_root()}).")
        ui.info("Nothing was installed system-wide, so there is nothing else to clean up.")
        return 0
    if r.get("errors"):
        return 1   # partial-removal errors already reported by the service
    ui.info("aborted; nothing removed.")
    return 3


def _fw_version(value):
    """Accept 257, 2.57, V2.57 (and the other supported catalogue versions)."""
    raw = str(value).strip().lower()
    if raw.startswith("v"):
        raw = raw[1:]
    norm = raw.replace(".", "")
    if norm not in firmware_catalogue.CATALOGUE:
        raise argparse.ArgumentTypeError(
            "unsupported firmware version %r (choose from %s)"
            % (value, ", ".join(sorted(firmware_catalogue.CATALOGUE, reverse=True))))
    return norm


def build_parser():
    p = argparse.ArgumentParser(prog="diskos-installer",
                                description="Standalone diskOS installer for the FiiO Snowsky Disc.")
    p.add_argument("--version", action="version", version=f"diskos-installer {__version__}")
    # no subcommand -> GUI (running ./diskos-installer with no arguments); subcommands = CLI
    sub = p.add_subparsers(dest="cmd", required=False)

    sub.add_parser("gui", help="launch the graphical installer (also the default with no arguments)")
    sub.add_parser("desktop-entry", help="add diskOS Disco! to your applications menu (opens without a terminal)")

    d = sub.add_parser("doctor", help="report host, bundled tools, device, and state")
    d.set_defaults(func=cmd_doctor)

    i = sub.add_parser("install", help="build from stock firmware and flash diskOS")
    i.add_argument("--firmware", help="FiiO official update .zip (optional: downloaded and verified when omitted)")
    i.add_argument("--firmware-version", type=_fw_version,
                   default=firmware_catalogue.DEFAULT_VERSION, metavar="VERSION",
                   help="official FiiO firmware version to download when --firmware is omitted: "
                        "257/V2.57 (default), 240/V2.40, 228/V2.28 or 209/V2.09")
    i.add_argument("--stock", help="pre-extracted stock rootfs.squashfs (instead of --firmware)")
    i.add_argument("--ui", help="diskOS UI binary (default: bundled mq_ui)")
    i.add_argument("--variant", choices=["public", "dev"], default="public",
                   help="public (no always-on shell; Debug Mode enables SSH on demand) or dev (adds an ALWAYS-ON PASSWORDLESS ROOT SHELL over "
                        "USB - anyone with physical access gets root every boot; dev devices only)")
    og = i.add_mutually_exclusive_group()
    og.add_argument("--no-ota", action="store_true",
                    help="build WITHOUT over-the-air updates: no OTA root key is baked, even if $DISKOS_OTA_ROOTPUB or a bundled key exists")
    og.add_argument("--ota-key", metavar="PATH",
                    help="bake YOUR OWN OTA root PUBLIC key (PEM, ECDSA P-256); the image then accepts only updates signed by it")
    i.add_argument("-y", "--yes", action="store_true", help="don't prompt before flashing")
    i.set_defaults(func=cmd_install)

    r = sub.add_parser("restore-stock", help="deactivate diskOS (reflash your saved stock rootfs)")
    r.add_argument("--firmware", help="FiiO update .zip (optional: downloaded and verified if no backup is saved)")
    r.add_argument("--firmware-version", type=_fw_version,
                   default=firmware_catalogue.DEFAULT_VERSION, metavar="VERSION",
                   help="official FiiO firmware version to download when needed: 257/V2.57 (default), 240, 228 or 209")
    r.add_argument("-y", "--yes", action="store_true", help="don't prompt before flashing")
    r.set_defaults(func=cmd_restore_stock)

    rm = sub.add_parser("remove", help="delete the installer and everything it created")
    rm.add_argument("-y", "--yes", action="store_true", help="don't prompt")
    rm.add_argument("--force", action="store_true", help="remove even if diskOS is still on the device")
    rm.set_defaults(func=cmd_remove)
    return p


def main(argv=None):
    raw = list(sys.argv[1:] if argv is None else argv)
    if raw == [firmware_fetch.MODE]:
        return firmware_fetch.helper_main(raw)
    args = build_parser().parse_args(argv)
    # no subcommand, or 'gui' -> launch the graphical installer (under the lock)
    if getattr(args, "cmd", None) in (None, "gui"):
        from diskos_installer import app
        with _Lock():
            return app.main()
    if args.cmd == "desktop-entry":
        from diskos_installer import app
        print("added: " + app.install_desktop_entry())
        return 0
    try:
        if args.cmd == "doctor":            # doctor is read-only; no lock needed
            return args.func(args)
        with _Lock():
            return args.func(args)
    except errors.DiskOSError as e:   # any coded installer error (Build/Flash/Preflight)
        ui.err(str(e))
        return 1
    except KeyboardInterrupt:
        ui.err("interrupted.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
