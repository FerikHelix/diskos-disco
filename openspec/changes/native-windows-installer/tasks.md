# Tasks

## 1. Licensing

- [ ] 1.1 Relicense `diskos_installer/` to GPL-3.0-or-later with file headers; update `LICENSE`, `NOTICE.md`, `README.md` and `CONTRIBUTING.md`; verify the licence statements agree everywhere

## 2. Native Windows tools

- [ ] 2.1 Port `build/build-windows-tools.sh`, `build/build-windows-driver.sh`, `build/build-windows.ps1` and `build/fetch-windows-sources.sh`; verify the scripts produce `vendor/windows-x86_64/{usbboot,bind_winusb,mksquashfs,unsquashfs}`
- [ ] 2.2 Pin tool sources and hashes in `build/windows-build.lock` and `build/WINDOWS_FROZEN_DEPENDENCIES.md`; verify a mismatched input fails the build
- [ ] 2.3 Run the built `usbboot --native-diagnostic`, `mksquashfs -version` and `unsquashfs -version` on a clean Windows 11 x64 host; verify all start without extra DLLs

## 3. USB and flashing

- [ ] 3.1 Port `windows_usb.py` with SetupAPI inventory, WinUSB binding and the elevated helper; verify mocked tests cover absent, phantom, ambiguous, driver-present and WinUSB-ready states
- [ ] 3.2 Wire `bundle.verify_windows_flash_bundle()`, the open/claim/control diagnostic and Disco's `flasher.py`; verify the E11x preflight codes still fail closed when the device or driver changes
- [ ] 3.3 Remove the usbipd path from Disco's platform probe; verify Windows preflight never invokes `wsl.exe` or `usbipd.exe`

## 4. Firmware acquisition

- [ ] 4.1 Add `firmware_catalogue.py` with the 209/228/240/257 ZIP pins and default 257; verify a consistency check matches `imagebuild.INSTALL_FW` and `PINNED_ROOTFS`
- [ ] 4.2 Port `firmware_download.py` and `net_tls.py` with the FiiO HTTPS allowlist, redirect refusal, size cap and cancellation; verify tests for success, hash mismatch, size mismatch, refused redirect, timeout and cancel
- [ ] 4.3 Wire the GUI default to download and verify V2.57, and keep a matching local ZIP as the offline path; verify a corrupted download starts no flash

## 5. Interface

- [ ] 5.1 Collapse the Windows tabs into one install flow with detected defaults and an Advanced area; verify the primary action needs no manual firmware path
- [ ] 5.2 Add a PyInstaller spec that bundles the native tools and Disco installer; verify the EXE runs from a clean folder on Windows 11 x64 with no WSL installed
- [ ] 5.3 Remove `windows/` and the WSL bootstrap code; verify `grep -ri "wsl\\|usbipd"` finds no runtime references

## 6. Tests and documentation

- [ ] 6.1 Extend `tests/` with catalogue, download refusal, WinUSB inventory and simplified preflight cases; verify the host Python suite passes
- [ ] 6.2 Update `docs/WINDOWS.md`, `README.md`, `docs/PRIVACY.md` and the error-code table for the native flow; verify every documented command and download URL works

## 7. Release verification

- [ ] 7.1 Build the Windows ZIP and record its checksums; verify the release workflow publishes the EXE, `_internal`, recovery notes and checksums together
- [ ] 7.2 Flash-test on real hardware: clean Windows 11 without WSL, unbound driver, bound driver, V2.57 install and restore stock; record firmware version, DRAM/NAND variant and results

## Workflow follow-up

- Archive the change after the real-device matrix and maintainer review are recorded.
- Keep the previous Windows release available for rollback.
