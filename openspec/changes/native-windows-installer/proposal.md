# Proposal

## Why

The Windows app currently needs WSL, a private Linux distro, usbipd-win and five tabs. Users must
also obtain FiiO's firmware ZIP themselves. Upstream diskOS already ships a native Windows
installer that binds the built-in WinUSB driver, flashes through a native `usbboot`, and downloads
and verifies the official firmware automatically. Disco should adopt that path.

## What Changes

- Replace the .NET + WSL + usbipd Windows app with a native PyInstaller build of Disco's installer.
- Add native Windows flashing tools (`usbboot`, `bind_winusb`, `mksquashfs`, `unsquashfs`) and
  their pinned build scripts.
- Bind the Disc's mask-ROM interface to Microsoft's built-in WinUSB driver through SetupAPI, with
  one administrator prompt and no Zadig.
- Add a pinned firmware catalogue and streaming downloader for the official FiiO ZIPs, verified by
  size and SHA-256 and cached locally; V2.57 is the default.
- Simplify the Windows flow to one primary Install action, with firmware version, own `mq_ui`
  file, update keys and restore under an Advanced section.
- Keep the Linux and macOS flows and the existing Tkinter interface, packaged natively.
- **BREAKING**: `diskos_installer/` moves from MIT to GPL-3.0-or-later to reuse upstream's
  Windows USB, firmware and networking modules.

## Capabilities

### New Capabilities

- `installer`: installation, restore, firmware acquisition and host integration for the Disc.

### Modified Capabilities

- None.

## Impact

- `diskos_installer/`: new Windows USB, firmware catalogue/download and TLS modules; changes to
  `bundle.py`, `flasher.py`, `service.py`, `app.py` and `platform_probe.py`.
- `vendor/windows-x86_64/`, `build/build-windows*.sh/ps1`, `build/fetch-windows-sources.sh`,
  `build/diskos-installer.spec`, `build/windows-build.lock`.
- `windows/` is retired; `docs/WINDOWS.md`, `README.md`, `CONTRIBUTING.md`, `LICENSE`, `NOTICE.md`
  and `docs/PRIVACY.md` are updated.
- New tests for firmware verification, download refusal, WinUSB inventory and the simplified
  preflight.
- Real-device flashing is required before release; the native Windows path is new hardware
  behavior, not a packaging-only change.
