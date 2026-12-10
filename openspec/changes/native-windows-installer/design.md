# Design

## Context

See proposal.md - Why. The current Windows app is a .NET WinForms wrapper that imports a private
WSL distribution and passes USB through usbipd-win. Disco's Python installer is MIT and calls
Linux-native `usbboot`, `mksquashfs` and `unsquashfs` from `vendor/linux-x86_64/`.

Upstream diskOS now ships a native Windows installer. Its pieces are the model to port:

- `diskos_installer/windows_usb.py`: SetupAPI inventory and WinUSB binding for
  `USB\VID_A108&PID_EAEF`, with an elevated fixed helper and an open/claim/control diagnostic.
- `diskos_installer/firmware_catalogue.py`: pinned URL, size and SHA-256 per firmware version.
- `diskos_installer/firmware_download.py` + `net_tls.py`: streaming download with an HTTPS host
  allowlist, redirect refusal, size cap, cancellation and atomic promotion.
- `build/build-windows-tools.sh`, `build-windows-driver.sh`, `build-windows.ps1`,
  `fetch-windows-sources.sh`, `windows-build.lock`, `WINDOWS_FROZEN_DEPENDENCIES.md`.

The V2.57 ZIP pin is
`https://fiio-firmware.fiio.net/DISC/SNOWSKY_DISC_update_20260909_v257.zip`,
105,680,009 bytes, SHA-256 `2bfad000609440bcbf492468e9e5f8f3d5e0bade797323431a15b5755688bfcf`.
Disco already pins the extracted V2.57 rootfs in `imagebuild.py`.

## Goals / Non-Goals

**Goals:**

- A native Windows EXE with no WSL, no private distro and no usbipd-win.
- Automatic, fail-closed firmware download with a pinned catalogue.
- One primary Install action with defaults; advanced choices available in place.
- Keep Disco's existing installer logic, error codes and Linux/macOS behavior.
- Preserve the fail-closed flashing and restore contract.

**Non-Goals:**

- Code signing the Windows binaries.
- Replacing the stock-player/audio boundary or the boot chain.
- Adding new firmware versions beyond the already supported 209/228/240/257.
- Changing the signed SD-update flow.

## Decisions

### Reuse upstream's GPL Windows modules and relicense the installer

Port `windows_usb.py`, `firmware_catalogue.py`, `firmware_download.py` and `net_tls.py`, adapting
paths and Disco-specific preflight. Reusing the tested code is safer than reimplementing USB
driver binding and TLS policy. This requires `diskos_installer/` to become GPL-3.0-or-later.

Alternative: clean-room reimplementation to keep MIT. Rejected for this change because it repeats
high-risk SetupAPI and download code.

### Keep Disco's Tkinter UI and package it with PyInstaller

Keep `diskos_installer/app.py` as the interface and build it with PyInstaller, replacing the .NET
wrapper. This preserves Disco's wording, error codes and restore flow while removing WSL.

Alternative: adopt upstream's `gui.py`. Rejected because its image-build and boot assumptions have
diverged from Disco.

### Use upstream's native tool build and qualification

Port the pinned Windows build scripts and produce `vendor/windows-x86_64/` with `usbboot`,
`bind_winusb`, `mksquashfs` and `unsquashfs`. Pin source commits and hashes as the macOS path
already does.

### Bind the built-in WinUSB driver, never a third-party driver

Use SetupAPI to bind Microsoft's `winusb.inf` to the exact mask-ROM instance, with one elevated
helper and no Zadig. Require the device identity, driver state and open/claim/control check to
agree before enabling Install.

### Pinned firmware catalogue with V2.57 default

Use upstream's four ZIP pins (209/228/240/257) and allowlist the two FiiO firmware hosts. Default
the UI to V2.57. Verify length and SHA-256 before ZIP parsing; cache under the installer state
directory; never redistribute the ZIP.

### Collapse the five tabs into one install flow

The first screen performs the host check, device check and firmware preparation. The primary
button installs with the latest interface and V2.57. Advanced options (firmware version, custom
`mq_ui`, keys, restore, update signing) expand in place. Remove the WSL setup/check screens.

## Risks / Trade-offs

- **Unsigned EXE and SmartScreen** → document **More info → Run anyway**; keep the binary
  reproducible and checksummed.
- **Administrator prompt for WinUSB** → one prompt, clearly explained; no flash during setup.
- **Native tools drift** → pin sources and hashes in `build/windows-build.lock` and fail the build
  on mismatch.
- **Firmware host/URL changes** → a failed pin is a visible, fail-closed error; a local ZIP remains
  available.
- **GPL relicensing** → update `LICENSE`, file headers, `NOTICE.md`, README and CONTRIBUTING in the
  same change; downstream users must be told.
- **Losing the WSL fallback** → the native path is new hardware behavior; require a real-device
  flash matrix before release and keep the previous release available for rollback.
- **Flasher divergence** → do not copy upstream's image build; port only the host/USB/download
  layers and keep Disco's `flasher.py` contract.

## Migration Plan

Ship a new Windows release with the native EXE and matching `_internal` files. Remove the WSL
setup instructions and `windows/` sources. Users on the old app can update normally; rollback is
the previous release ZIP. Linux/macOS users see no packaging change.

## Open Questions

- Code signing is deferred; it changes distribution trust but not the behavior in this change.
