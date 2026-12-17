# Disco! for Windows

[README](../README.md) · [Tour](DISCO_TOUR.md) · [SD updates](UPDATING.md)

The Windows installer is a native app: no virtual machine, Linux environment or USB bridge is needed. It checks
your PC, sets up Microsoft's built-in WinUSB driver with one administrator approval, downloads and verifies FiiO's
official firmware, installs Disco on your Disc and makes updates for the SD card. Give it about half an hour the
first time.

**[Download diskOS-Disco-for-Windows.zip](https://github.com/zmd22/diskos-disco/releases/latest/download/diskOS-Disco-for-Windows.zip)**

> [!NOTE]
> A few honest words first: Disco is a hobby project, provided as-is. The Windows app has worked well for people,
> but it's unofficial and there's no support for Windows-specific problems. Back up your music before you start, and
> keep the stock backup the app makes. Not affiliated with FiiO or Snowsky.

## Before you start

| You'll need | |
|---|---|
| A PC | Native Windows 11 x64, with about 10 GB free. Windows 10 22H2 might work but isn't tested. ARM and 32-bit Windows are not supported. |
| Internet | For the first install, so the app can download FiiO's firmware. A matching local firmware ZIP also works offline. |
| Your Disc | On FiiO firmware **V2.57**, charged, and connected with a USB **data** cable straight to the PC (no hub). |
| FiiO's firmware | Downloaded and verified automatically: `SNOWSKY_DISC_update_20260909_v257.zip`. You can instead choose a local ZIP in Advanced options. |

Install over FiiO's stock V2.57, not over another diskOS build.

## Getting started

1. Extract the **whole** ZIP and keep `diskos-installer.exe`, `diskos-installer-cli.exe`, `_internal` and the other
   files together in the same folder.
2. Run `diskos-installer.exe`. Windows may say *"Windows protected your PC"*, because the app isn't code-signed.
   Click **More info › Run anyway**.
3. The single install screen checks Windows, the bundled tools, the interface files and the Disc. Windows does not
   need administrator rights except for the one-time **Set up USB driver** step.

The app reads:

- **Firmware:** defaults to FiiO's official V2.57 ZIP, downloaded from FiiO and verified by exact size and SHA-256
  before use. Cached only after verification, so later installs/restores reuse it.
- **Interface:** the latest bundled `mq_ui`; no separate file is needed.
- **Update keys:** new keys go in `Documents\diskOS Keys`, or use an existing keys folder. A Disc only accepts
  updates signed with the keys it was installed with, so back the folder up.
- **Disc:** switch the Disc off, hold **Volume Down** and plug in USB. The screen stays black; that's normal. The
  app finds it automatically.

Click **Install diskOS Disco!** and confirm. If the Disc appears with no usable WinUSB binding, click
**Set up USB driver** and approve the administrator prompt (Windows may ask for administrator credentials). That
only binds Microsoft's built-in WinUSB driver to this exact Disc; no flash starts during setup. The installer then
backs up the Disc's original system and installs Disco. The flash takes about 20 minutes: keep the Disc connected
and keep the PC awake until it says **Done**.

> [!IMPORTANT]
> Copy `Documents\diskOS Keys` somewhere safe and private. Without it you'll have to reinstall to update, and anyone
> who has `leaf.key` could install updates on your Disc.

## Advanced options

Click **Advanced options** on the same screen for:

- **Firmware version:** choose V2.57 (default), V2.40, V2.28 or V2.09, downloaded from FiiO and verified. Or click
  **Choose…** and pick a matching official FiiO firmware ZIP you already have for an offline install.
- **Interface:** the bundled interface, or an `mq_ui` file on this PC.
- **Update keys:** create new keys or choose your existing keys folder.
- **Update from the SD card:** sign a version with your keys and write the six-file `diskos-update` folder to a
  removable SD card (or a folder you choose). Signing needs your existing keys; put the card in the Disc and choose
  **Settings › System › Maintenance › Update from SD Card › Update**, then restart, or see [Updating](UPDATING.md).
- **Restore stock:** put FiiO's firmware back using the backup made during install (your music stays), or choose a
  matching official ZIP / download the pinned version automatically.
- **Delete this installer's saved files:** remove the saved stock image, verified firmware cache and build files.
  Your keys and the Disc are not touched.

## Firmware download problems

Downloads use HTTPS to FiiO's firmware hosts only, follow at most five redirects to allowed hosts, and respect the
usual `HTTPS_PROXY`/`NO_PROXY` environment variables. `SSL_CERT_FILE` can add a CA bundle. The installer never
redistributes FiiO firmware; **Delete this installer's saved files** deletes the verified cache too.

| Code | What to do |
|---|---|
| `E160`-`E162` | Download error/timeout: check the connection and retry. |
| `E163` | Download took too long: retry, or download the ZIP in a browser and use Advanced options to pick it. |
| `E164` | TLS/certificate check failed: check the computer's date and network proxy/TLS settings, or use a local ZIP. |
| `E165` | FiiO returned an HTTP error: try again later, or use a local ZIP. |
| `E166` | URL/redirect refused: the download host was not FiiO's allowlisted HTTPS host; use a local ZIP. |
| `E167`-`E168` | Size or SHA-256 mismatch: the transfer was incomplete or not the pinned official file; retry, or use a local ZIP. |
| `E169` | Disk full: free space and retry. |
| `E170` | Download cancelled: the partial file was removed; retry starts from byte zero. |

## Fixing problems

| What you see | Try this |
|---|---|
| "Windows protected your PC" | **More info › Run anyway**. |
| Unsupported host (`E101`) | The installer needs native Windows 11 x64; ARM, 32-bit Windows and non-native Python are not supported. |
| Missing or stale tools (`E102`, `E103`, `E104`, `E117`) | Extract the complete ZIP again, keeping `_internal` next to the EXE. Don't copy a lone EXE out of the folder. |
| **No Disc found** (`E110`) | Switch the Disc off, hold Volume Down, plug in a USB data cable directly (no hub), then click **Look again**. |
| More than one mask-ROM device (`E111`) | Unplug other Ingenic devices and retry. |
| WinUSB not bound (`E114`) | Click **Set up USB driver** and approve the administrator prompt. |
| WinUSB access check failed (`E115`, `E128`) | Reconnect the Disc in mask-ROM mode, close other USB tools and retry, or power-cycle into fresh mask-ROM mode. |
| Sleep could not be inhibited (`E116`) | Fix Windows power-request access or power settings and retry preflight. |
| Administrator approval cancelled (`E118`) | Click **Set up USB driver** again when ready. |
| Administrator credentials needed (`E119`) | Ask an administrator to approve driver setup. |
| Device or driver changed (`E126`, `E127`) | Reconnect only the Disc; an unfamiliar driver is never replaced. Check the driver state before retrying. |
| Install stops (`E2xx`, `E3xx`) | Nothing is written before preflight or the base check passes. Keep the log and [open an issue](https://github.com/zmd22/diskos-disco/issues); if flashing already started and the result is unknown/timed out (`E301`, `E302`, `E303`, `E310`, `E321`), wait at least 25 minutes and follow `RECOVERY.txt` in the extracted ZIP. |
| The SD update is refused | Use the keys you installed with, and copy all six files. See [Updating](UPDATING.md#troubleshooting). |
| The Disc starts in FiiO's interface | Hold Volume Up while switching on, then set **Settings › System › Controls › Default UI** to **diskOS**. |
| Odd behaviour after another diskOS build | **Settings › System › Maintenance › Reset diskOS Settings**. |

More ways back: [Going back](../README.md#going-back) and [Flashing and switching](SWITCHING.md).

## What the app puts on your PC

Everything is per-user under `%LOCALAPPDATA%\diskos-installer` (or `DISKOS_INSTALLER_HOME` if set):

- `stock\`: the saved stock image used by **Restore stock**. Keep it if you might restore later.
- `firmware\`: verified downloaded FiiO firmware ZIPs. Delete them from Advanced options at any time.
- `build\`, `state.json`, logs: the last build and record.

Your keys are in `Documents\diskOS Keys` if the app made them. The installer folder itself can be deleted to
uninstall; nothing is installed system-wide and nothing runs when Windows starts. Driver setup uses Windows'
built-in WinUSB driver only, not a third-party driver package.

## Command line

`diskos-installer-cli.exe` runs the same engine without the window:

```powershell
diskos-installer-cli.exe doctor
diskos-installer-cli.exe install
diskos-installer-cli.exe install --firmware "C:\Users\you\Downloads\SNOWSKY_DISC_update_20260909_v257.zip"
diskos-installer-cli.exe install --firmware-version 240
diskos-installer-cli.exe restore-stock
diskos-installer-cli.exe remove
```

`install` without `--firmware` downloads and verifies the selected official version (V2.57 by default). Run
`--help` for options; `-y` skips the final confirmation prompt. Never run setup with `sudo`/administrator privileges
except the one-time driver setup prompt.

## Privacy

The app goes online only to download the selected official firmware ZIP from FiiO's allowlisted HTTPS hosts
(and, when connecting through a proxy, to that proxy). It does not check for or download app updates. Your
firmware images, keys and music stay on your PC. More in [Privacy](PRIVACY.md).

## How it works

The installer is Python with a Tkinter interface, bundled with PyInstaller into `diskos-installer.exe` (windowed)
and `diskos-installer-cli.exe` (console) sharing `_internal\`. It talks to the Disc through native Windows
SetupAPI/WinUSB and a small elevated helper that binds Microsoft's built-in WinUSB driver. The verified native
tools (`usbboot.exe`, `mksquashfs.exe`, `unsquashfs.exe`) and MSYS2 runtime DLL are bundled in
`_internal\vendor\windows-x86_64\`; before any USB check the app re-hashes the tools against `MANIFEST.txt` and
checks their PE DLL closure. `RECOVERY.txt` in the ZIP has the 25-minute wait instructions for an interrupted or
unknown flash result.

## Building the Windows package

Native tools are built in MSYS2 x86_64:

```sh
bash build/build-windows-tools.sh     # writes vendor/windows-x86_64/
bash build/fetch-windows-sources.sh   # fetch/authenticate the pinned MSYS2 runtime source (outside the checkout)
```

Then, from the repo root in native Windows x64 Python 3.11-3.14:

```powershell
powershell -File build/build-windows.ps1
```

The build checks pinned inputs in `build/windows-build.lock`, installs the hash-locked PyInstaller closure into a
fresh venv, bundles `build/diskos-installer.spec`, writes `SHA256SUMS` and produces a deterministic
`diskOS-Disco-for-Windows.zip`. See `build/WINDOWS_FROZEN_DEPENDENCIES.md` and `licenses/windows/README.md` for
licences and corresponding source. A clean Windows 11 x64 run and real-Disc flash tests are required before a
release is qualified.
