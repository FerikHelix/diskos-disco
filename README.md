<h1 align="center">diskOS Disco!</h1>

<p align="center">
  <b>Your music. Your kind of Disco.</b><br>
  A touch interface for the round screen of the FiiO Snowsky Disc, built on
  <a href="https://github.com/b0hemia/diskos">b0hemia's diskOS</a>.
</p>

<p align="center">
  <img src="docs/site/zune-300.jpg" width="1000" alt="Zune theme by namastecoconut-imagined: Menu, Now Playing and Immersive">
</p>

<p align="center">
  <a href="https://github.com/zmd22/diskos-disco/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/zmd22/diskos-disco?label=Disco!&color=B36BFF&style=flat-square"></a>
  <img alt="Firmware V2.57" src="https://img.shields.io/badge/firmware-V2.57-4AD8FF?style=flat-square">
  <img alt="Status: experimental" src="https://img.shields.io/badge/status-experimental-FFB45A?style=flat-square">
  <a href="ui/COPYING"><img alt="UI GPL-3.0-or-later" src="https://img.shields.io/badge/UI-GPL--3.0--or--later-62F28C?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://zmd22.github.io/diskos-disco/"><b>Website</b></a> ·
  <a href="https://github.com/zmd22/diskos-disco/releases/latest"><b>Download</b></a> ·
  <a href="#install"><b>Install</b></a> ·
  <a href="#updates-from-the-sd-card">Update</a> ·
  <a href="docs/DISCO_TOUR.md">Tour</a> ·
  <a href="docs/README.md">All docs</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

> [!CAUTION]
> Disco is a hobby project, provided as-is with no warranty. An interrupted flash can brick the Disc, so back up your
> music and keep the stock backup the installer makes. Not affiliated with FiiO, Snowsky or Ingenic.

## Fork changes from diskOS

Disco is built on [b0hemia's diskOS](https://github.com/b0hemia/diskos): the reverse engineering, installer,
boot/recovery chain, signed updates and base UI. The table below lists the Disco fork's changes on top of that
base, with community credits where work was contributed. Per-release details are in the
[changelog](CHANGELOG.md) and [release notes](docs/releases/).

| Area | Before | After / improvement | Credit / status |
|---|---|---|---|
| Installers and firmware | Windows needed WSL, a Linux environment and usbipd-win; users had to find and supply the FiiO firmware ZIP | Native Windows 11 app with bundled WinUSB/usbboot/squashfs tools, refreshed Linux packages, and verified automatic firmware download for V2.09-V2.57 with HTTPS allowlist, size/SHA-256 checks, cache and local fallback | zmd22; Windows real-hardware flashing and automatic-download install are still in progress |
| Themes and appearance | Base diskOS look and fixed themes | Nine themes: Disco, Zune, Graphite, Braun 2.0, Null and Squash, plus Ring, Braun and Stone; light/dark/auto appearance, accents and per-theme options | zmd22; Zune direction by namastecoconut-imagined; Graphite by ericklv |
| Library and navigation | Basic lists and screen stack | Artwork list, cover wall and Coverflow, Wheel lists, letter wheel, A-Z keypad, round track menus, Shade Quick Settings and Immersive edge shortcuts | zmd22 |
| Immersive and lyrics | Basic Now Playing playback view | Spinning record, CD or cover Immersive with controls and shortcuts; progressive line motion and word highlighting, estimated timing for line-only lyrics, tap-to-seek | zmd22; progressive lyrics by Grippy98 |
| Audio and Bluetooth | Stock SBC/AAC/LDAC only; no aptX; USB DAC showed the local track rate; limited Ogg covers | Built-in aptX and aptX HD through BlueALSA, codec choice, crash guard, Quiet Wi-Fi for Bluetooth, correct USB DAC sample-rate display, Ogg Opus/Vorbis covers | zmd22; USB DAC rate by powahbeng; Ogg covers by mean-ui-thread; Ogg Opus by ingvarr777 |
| Built-in apps and games | Boomshine, Cat Dash and utility apps | Added Flappy Bird and Space Invaders with landing pages, persistent best scores and screen-off pause; Weather, Listening Stats, SongSphere, Album Roulette and Disc Shelf remain built in | zmd22; Cat Dash by ericklv |
| Power and system controls | Screen Off could leave the panel black; no lock on timeout; screensaver showed the last local song | Lock on timeout, Screen Off recovery fix, screensaver shows USB DAC, BT DAC, AirPlay or USB storage, and USB-C output routing | zmd22; fixes by ericklv, powahbeng and dickofn |
| Round-screen layout | Clipped headers, overflow and uneven empty/error states across themes | 360x360 audit matrix (722 host renders), bezel-safe headers and controls, fitted or truncated labels with horizontal scrolling only, clearer loading/empty/error states, documented masked-list exceptions | zmd22; host-tested, final wide device review pending |
| Touch controls | Narrow hit areas on volume arcs, seek lines, sliders and small buttons; drags could be stolen by navigation | Shared 44 px minimum effective hit areas without changing visuals; consistent press, drag, release and press-lost handling with gesture arbitration | zmd22; host-tested, device touch feel check pending |
| Animations and transitions | Mixed timing and easing rules; stale callbacks and flicker during rapid navigation | Shared motion tokens and generation-safe animation lifecycle; interrupt-safe screen transitions, less full-screen redraw, hidden-label animation stop | zmd22; host-tested, device smoothness review pending |
| Battery and background work | Hidden timers, polls and game timers kept running and waking the CPU | Visibility and state-gated timers and polls through `power_sched`; hidden game, saver and overlay timers pause; keep-alive allowlist documented; host `power-test` diagnostics | zmd22; host diagnostics only, real-Disc battery measurement deferred, no battery-drain claim |
| Runtime performance | Repeated BT/Wi-Fi `/proc` probes on Quick Settings paint; Quick Settings trees rebuilt on every entry; two artwork decodes per cover; Null drag style churn | Cached radio probes (3 s), reused Quick Settings trees when config is unchanged, one `art-sharp` decode for cover/thumb/backdrop/sharp, fewer Null drag style writes. Host before/after: startup first frame 3-8% faster, Quick Settings entry 64-88% faster, Quick Settings idle 55-86% less, cover+sharp decode 50.8 -> 37.6 ms | zmd22; real-Disc test accepted as faster and good; MSA evaluation left disabled |
| CJK text | Japanese and Korean titles often rendered as tofu; Null and Graphite missed the fallback chain | JIS X 0208 kana and kanji, all modern Hangul syllables (U+AC00-U+D7A3), fallback in every theme while Latin keeps the theme font, coverage tests | zmd22; released in 3.7.3 |
| Project and verification | Ad-hoc checks and scattered notes | OpenSpec specs and change archives, audit docs (`POWER_AUDIT`, `SCREEN_AUDIT`, `TOUCH_AUDIT`), host diagnostics (`runtime_perf_test`, `power-test`, `touch-test`, `motion-test`, `screen_audit_test`), game/CJK tests and pinned MIPS toolchain build flow | zmd22 |

**Verification notes:** host tests cover all dev features. Runtime performance was accepted on the real Disc.
Automatic firmware download, final device touch/motion/screen/game reviews and native Windows real-hardware
flashing are still in progress or pending.

## What you get

- **Nine themes:** Disco, Zune, Graphite, Braun 2.0, Null and Squash, plus the classic Ring, Braun and Stone.
- **A library built around artwork:** albums as a list, a wall of covers or Coverflow; Wheel scrolling; A-Z jumps.
- **Immersive mode:** a spinning record, CD or cover, with lyrics that light up word by word.
- **Built-in apps and games:** Weather, Listening Stats, SongSphere, Album Roulette, Disc Shelf, Boomshine, Cat Dash, Flappy Bird and Space Invaders.
- **Bluetooth** with SBC, AAC, LDAC and aptX / aptX HD ([experimental](docs/BLUETOOTH.md)).
- **Updates from the SD card**, signed with your own keys, with automatic rollback if something goes wrong.

FiiO's own player still handles the audio underneath; Disco is everything you see and touch. Take the
[tour](docs/DISCO_TOUR.md) for more.

**New in 3.8.0:** built-in Flappy Bird and Space Invaders, the round-screen layout and touch target passes,
smoother interrupt-safe motion, faster startup, Quick Settings and artwork performance, and visibility-gated
background timers. [Release notes](docs/releases/v3.8.0.md)

## Install

You need:

- a Disc on **FiiO firmware V2.57**: stock, not upstream diskOS or another build ([how to go back](#going-back)),
- an internet connection for the first install: the installer downloads and verifies FiiO's official V2.57 firmware ZIP automatically (a local `--firmware` ZIP still works offline),
- a USB data cable, plugged straight into the computer (no hub),
- about 30 minutes.

| Your computer | How |
|---|---|
| **Windows 11** | Download **[diskOS-Disco-for-Windows.zip](https://github.com/zmd22/diskos-disco/releases/latest/download/diskOS-Disco-for-Windows.zip)**, extract the whole folder and run `diskos-installer.exe`. [Windows guide](docs/WINDOWS.md) |
| **Linux** | Install the Fedora or Arch package from the [latest release](https://github.com/zmd22/diskos-disco/releases/latest), or use the command line below. [Linux guide](docs/LINUX.md) |
| **macOS** | Command line. [macOS guide](docs/MACOS.md) |

The Windows and Linux apps are experimental. Already running Disco? [Update from the SD card](#updates-from-the-sd-card)
instead.

### Command line (Linux)

From the release source or a clone (`payload/mq_ui` is prebuilt):

```sh
sh ui/tools/owner-keys/diskos-keys.sh          # once: make your update keys in ./diskos-keys/ (optional, recommended)
cp diskos-keys/diskos-root.pub.pem payload/
./install.sh                                   # once: set up this computer
./diskos-installer install \
  --variant public \
  --ui payload/mq_ui \
  --ota-key payload/diskos-root.pub.pem         # leave this out if you made no keys
```

The installer downloads the official FiiO firmware into its state folder, checks the exact size and SHA-256, and
reuses that verified copy next time. To install offline, add `--firmware SNOWSKY_DISC_update_20260909_v257.zip`; use
`--firmware-version 240` (or 228/209) to choose another supported stock version. The Linux app has the same automatic
download, a version dropdown and a Cancel button during the download.

When asked, put the Disc in flash mode: switch it off, hold **Volume Down** and plug in USB. The screen stays black;
that's normal. If you made keys, check that the `ota: ON … key sha256` line matches
`sha256sum payload/diskos-root.pub.pem` before you answer `y`. Always use `--variant public`; `dev` turns off USB
storage.

### Firmware download problems

Downloads use HTTPS to FiiO's firmware hosts only, follow at most five redirects to allowed hosts, and respect the
usual `HTTPS_PROXY`/`NO_PROXY` environment variables. `SSL_CERT_FILE` can point at a custom CA bundle. The installer
never redistributes FiiO firmware; `remove` deletes the verified cache too.

| Code | What to do |
|---|---|
| `E160`–`E162` | Download error/timeout: check the connection and retry. |
| `E163` | Download took too long: retry, or download the ZIP in a browser and pass `--firmware`. |
| `E164` | TLS/certificate check failed: check the computer's date and network proxy/TLS settings, or use a local ZIP. |
| `E165` | FiiO returned an HTTP error: try again later, or use a local ZIP. |
| `E166` | URL/redirect refused: the download host was not FiiO's allowlisted HTTPS host; use a local ZIP. |
| `E167`–`E168` | Size or SHA-256 mismatch: the transfer was incomplete or not the pinned official file; retry, or use a local ZIP. |
| `E169` | Disk full: free space and retry. |
| `E170` | Download cancelled: the partial file was removed; retry starts from byte zero. |

Without keys, Disco works, but you can't install updates from the SD card later. Keep the `diskos-keys` folder
private and backed up: it's the only way to sign updates for your Disc.

## Updates from the SD card

Once Disco is installed, new versions go on through the SD card. No reflashing.

1. **Make a signed update.** Use Advanced options in the Windows app, the Update tab in the Linux app, or the command line:
   `sh ui/tools/owner-keys/diskos-sign.sh path/to/mq_ui 3.7.2` (writes `./diskos-update/`).
2. **Copy the six files** into `diskos-update/` at the root of the SD card, overwriting the old ones.
3. **On the Disc:** **Settings › System › Maintenance › Update from SD Card › Update**, then restart.

The new version starts on trial. Play music for a few minutes (or tap **Keep**) and it stays; if it fails, the Disc
goes back to the previous version by itself. Details and troubleshooting: [Updating](docs/UPDATING.md).

## Known limits

- FiiO firmware V2.57 only.
- **Boots into FiiO's screen after installing?** A "Default UI: Stock" choice from before survived the flash. Hold
  **Volume Up** at power-on, then set **Settings › System › Controls › Default UI** to **diskOS**.
- **Odd behaviour after trying another diskOS build?** **Settings › System › Maintenance › Reset diskOS Settings**
  (keeps music, Wi-Fi, Bluetooth and audio settings).
- **FiiO's screen appears out of nowhere?** Disco stopped; restart the Disc. The reason is in
  `/usr/data/diskos_boot.log`.
- Covers are cached only when the SD card has at least 500 MB free.
- Scripts: Latin, Greek, Cyrillic, Thai, Korean, Japanese and common Chinese. No right-to-left or Indic scripts.
- No over-the-air updates: use the SD card or reinstall.
- Bluetooth codecs are experimental; press Play after switching headphones. No aptX Adaptive or Lossless.
  [More](docs/BLUETOOTH.md#known-limits)

## Going back

- **Switch to FiiO's interface:** **Settings › System › Controls › Default UI › Stock**. Holding **Volume Up** at
  power-on boots the other one, once.
- **Remove Disco:** the Restore tab in the apps, or `./diskos-installer restore-stock`. This flashes back the backup
  made during install. Windows keeps it in `%LOCALAPPDATA%\diskos-installer\stock`; copy it somewhere safe.
- What stays and what goes in each case: [Flashing and switching](docs/SWITCHING.md).

## Build it yourself

[UI source and build](docs/UI.md) · [Build and test workflow](docs/DEV_WORKFLOW.md) · [Contributing](CONTRIBUTING.md)

## Thanks

- **[b0hemia](https://github.com/b0hemia/diskos)** for diskOS: the reverse engineering, installer, boot and recovery
  chain, signed updates and the base UI. [Support b0hemia on Ko-fi](https://ko-fi.com/b0hemia).
- **[namastecoconut-imagined](https://github.com/namastecoconut-imagined/diskos-disco-zune)** for the original Zune
  theme Disco's Zune is built on.
- **[ericklv](https://github.com/ericklv)** for Graphite, Cat Dash, the Screen Off fix and Disc Shelf fixes.
- **[Grippy98](https://github.com/Grippy98)** for progressive lyrics and the Disc Shelf SMB fix.
- **[powahbeng](https://github.com/powahbeng)** for USB DAC sample-rate display and screensaver mode support.
- **[mean-ui-thread](https://github.com/mean-ui-thread)** for Ogg Opus and Vorbis cover art.
- **[ingvarr777](https://github.com/ingvarr777)** for Ogg Opus support, and **@dickofn** for the lock-on-timeout
  investigation and measurements.
- **diskOS and Disco contributors** for reports, testing and patches.
- **[LVGL](https://lvgl.io)**, SQLite, jsmn, musl, Inter, Montserrat, Font Awesome and everything in
  [NOTICE.md](NOTICE.md).
- **Dieter Rams** and the Braun SK4, the inspiration for the Braun themes.
- FiiO / Snowsky for the hardware (no affiliation).

Early commits by "disco" are the maintainer ([zmd22](https://github.com/zmd22)) under a misconfigured email.

## License

diskOS Disco! (installer, scripts, tests, docs and [ui/](ui/)) is free software under the
**GNU GPL v3.0 or later** ([LICENSE](LICENSE), [ui/COPYING](ui/COPYING)). Earlier releases were MIT;
their permission is kept in [licenses/MIT-diskos-pre-native-windows.txt](licenses/MIT-diskos-pre-native-windows.txt).
Bundled third-party components keep their own licences: [NOTICE.md](NOTICE.md), [SPL_SOURCE.md](SPL_SOURCE.md),
[licenses/](licenses/).

> [!WARNING]
> Don't share the `diskos_*.bin` images the installer builds; they contain FiiO's root filesystem.
