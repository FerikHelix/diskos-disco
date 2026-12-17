# Windows x64 frozen dependency inventory

This file records the Windows build inputs and the notices that must travel with a
frozen Windows onedir build. `build/build-windows.ps1` creates a fresh per-run
Python venv and builds `diskos-installer.exe` (GUI) and
`diskos-installer-cli.exe` (CLI) with shared `_internal/` files. The published
source release is unaffected; a Windows ZIP is built only by the Windows host.

## Python build and runtime pins

- Host: native Windows x64 CPython 3.12.10 (supported range >=3.11,<3.15).
- Lock: `build/windows-build.lock` pins PyInstaller 6.16.0 and its complete
  wheel closure with exact versions and SHA-256 hashes. Install with
  `pip install --require-hashes --only-binary=:all: -r build/windows-build.lock`
  (optionally `--no-index --find-links <wheelhouse>`).
- Runtime dependencies: `pyusb==1.3.1` and `pycryptodome==3.23.0` from
  `requirements.txt`; `certifi` and `platformdirs` are pinned because the
  PyInstaller closure uses them. No unhashed fallback is permitted.
- Windows does not use pyusb for device discovery: `windows_usb.py` uses the
  built-in SetupAPI/CM APIs and the elevated `bind_winusb.exe` helper. Pyusb is
  retained only for the shared package and non-Windows hosts.

## Native Windows tools

`build/build-windows-tools.sh` runs in MSYS2 x86_64 with the pinned UCRT64 and
MSYS packages and writes `vendor/windows-x86_64/`:

| Output | Source / version | License |
|---|---|---|
| `mksquashfs.exe`, `unsquashfs.exe` | squashfs-tools 4.6.1 + LZO 2.10 (`corresponding-source/squashfs-tools_4.6.1.orig.tar.gz`, `corresponding-source/lzo2_2.10.orig.tar.gz`, `corresponding-source/msys2-squashfs.patch`) | GPL-2.0-or-later |
| `usbboot.exe` | `src/usbboot/usbboot.c` + static libusb 1.0.27 (`corresponding-source/libusb-1.0_1.0.27.orig.tar.bz2`) | GPL-2.0-or-later for usbboot, LGPL-2.1-or-later for libusb |
| `bind_winusb.exe` | `src/windows-driver/bind_winusb.{c,rc,manifest}` | GPL-3.0-or-later (project code) |
| `msys-2.0.dll` | MSYS2 runtime 3.6.10-6 | LGPL-3.0-or-later with Cygwin linking exception and per-file notices |
| `my_write6_dram.bin`, `disc_spl_lpddr3.bin` | byte copies of tracked device blobs from `flash/` | see `NOTICE.md` / `SPL_SOURCE.md` |
| `MANIFEST.txt` | generated SHA-256 inventory of all inputs and outputs | build receipt |

The build script verifies the pinned source archive hashes before extraction and
fails on a mismatch. UCRT and gcc runtime libraries are statically linked or
supplied by Windows 10+; `msys-2.0.dll` is the only adjacent runtime DLL. Do not
ship arbitrary DLLs beside the tools. `build/verify` checks in
`diskos_installer/bundle.py` re-hash inputs/outputs and inspect the PE import
closure before any USB diagnostic or flash.

MSYS2 runtime source is fetched/authenticated separately by
`build/fetch-windows-sources.sh` (pinned `msys2-runtime-3.6.10-6.src.tar.zst`,
SHA-256 `1d06b1482199ca8adaea770c4b596ec3adb2749345ef81a5d111cb792f0f1643`,
plus detached signature). Keep the source archive and signature with the
release or reconstruct them using that script; do not commit the large asset.

## Notices to ship

`NOTICE.md` indexes the full license texts in `licenses/` (GPL-2.0,
LGPL-2.1, GPL-3.0, pyusb, pycryptodome, Python and fonts). For a Windows
package also preserve `LICENSE`, `NOTICE.md`, `build/windows-build.lock`,
`build/WINDOWS_FROZEN_DEPENDENCIES.md`, `build/WINDOWS_RECOVERY.txt` and the
sources/sidecars described above. PyInstaller's bootloader is GPL-2.0 with the
bootloader exception; CPython, Tcl/Tk and the VC/UCRT runtime have their own
redistribution terms and notices in `licenses/`. The MSYS2 runtime has
LGPL-3.0-or-later plus Cygwin exception terms; include the MSYS2 runtime
notices and corresponding source/relink information with any redistributed
frozen package.

## Build and verification

```sh
bash build/build-windows-tools.sh          # MSYS2 x86_64; writes vendor/windows-x86_64/
powershell -File build/build-windows.ps1   # native Windows x64 Python + PyInstaller
```

The PowerShell wrapper refuses another wheel/interpreter mismatch, installs the
hash-locked closure into a fresh venv, builds `diskos-installer.spec` onedir,
copies recovery/license sidecars, writes a sorted `SHA256SUMS` and packages the
ZIP deterministically. A real clean Windows 11 x64 run and real-Disc flash tests
remain release qualification gates (`build/windows-qualification` is represented
by the OpenSpec change tasks 2.3, 5.2, 7.1 and 7.2).
