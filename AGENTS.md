# AGENTS.md

diskOS Disco: an LVGL UI (`mq_ui`) for the FiiO Snowsky Disc (Ingenic X2000, MIPS32), layered over
FiiO's stock firmware and audio engine, plus a Python installer. Not a desktop app; most changes
touch a real device.

## Read first

- [`agents/AGENTS.md`](agents/AGENTS.md) - hardware facts and device-safety rules. Read before
  asserting how the device behaves or planning anything that touches flashing.
- [`docs/SOURCE_MAP.md`](docs/SOURCE_MAP.md) - who owns which area of the source.
- [`docs/DEV_WORKFLOW.md`](docs/DEV_WORKFLOW.md) - build, verify, deliver.
- [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) - branch and release rules.

Docs describe the 3.7.2 baseline; `dev` may be ahead. Verify claims against code/config, not prose.

## Branch and release discipline

- Work on `dev`. `main` is releases only; tagging, merging to `main`, packaging and force-pushes
  need explicit maintainer approval.
- Any change under `ui/` (docs included) changes the payload source hash. Never edit a recorded
  hash to make a changed tree look like it built an old payload.
- `ui/README.md` is historical and kept unchanged because the payload manifest hashes it. Current
  guidance lives in `docs/UI.md`.

## Build and verify

Shell scripts assume Linux/macOS (bash, make, qemu). On Windows, run them under WSL or the
`ui/Dockerfile` builder.

```sh
make -C ui                                   # device build; needs the pinned mipsel-musl toolchain
make -C ui CROSS= host-render                # native preview -> ui/tests/host_build/host-render
make -C ui check-theme                       # colour/font role gate (also runs inside `make -C ui`)
make -C ui/tests run                         # host C tests, ASan/UBSan
python3 ui/tests/<name>_test.py              # focused host-render/behaviour tests
python3 tests/test_<name>.py                 # installer/boot/OTA unittest suites
```

- Toolchain: GCC 11.2.0 / musl 1.2.6, static MIPS32r2/o32, FP64, NaN2008 (recipe in
  `ui/toolchain/mcm-config.mak`). Generic mipsel compilers build but are far slower on device.
  `ui/Dockerfile` builds the pinned toolchain.
- Device builds go through `ui/tools/build_device.py --toolchain ... --cache ... --out ...`; it
  keeps MIPS and host objects in separate trees and refuses to overwrite a different release.
- Boot/OTA suites shell out to `qemu-mipsel-static` and firmware fixtures; read the test docstring
  before running individual files, and report real failures (including pre-existing ones).
- Installer: `bash build/build.sh`. It needs native tools in `vendor/<os>-<arch>/`; see
  `build/NATIVE_TOOLS.md`. `build/dist/diskos-installer doctor` is the smoke test.

## Deployment rules

- UI changes deploy **only** via signed SD updates (`docs/UPDATING.md`). Never replace
  `/usr/data/mq_ui` over SSH and never kill `mq_player` (it owns the SD card; the Disc reboots).
- First installs, boot-chain/rootfs changes and root-key changes require the installer and a real
  device. A clean build, typecheck or host render is not hardware validation.
- Never commit signing keys, device identifiers, FiiO firmware/rootfs, or generated
  `diskos_*.bin`/`*.squashfs` images (see `.gitignore`).

## Conventions that trip up agents

- Every on-screen colour must be a theme role (`TC(...)`); every font a font role (`TF(...)`).
  `ui/theme.c` is the only place RGB becomes a colour. `check-theme` fails the build otherwise.
- Never enable vertical label scrolling; labels fit, wrap, truncate or scroll horizontally
  (`docs/DESIGN_SYSTEM.md`).
- `mq_ui` talks to the stock `mq_player` over POSIX message queues `/ui` and `/player`; it does not
  replace the audio engine. IPC details: `docs/COMMAND_MAP.md`.
- `DISKOS_VERSION` (internal update path) and `DISCO_VERSION` (user-visible) are different numbers
  in `ui/version.h`. Keep `DISCO_TEST_LABEL` empty for releases.
- UI strings must avoid typographic dashes, curly quotes and ellipses (`make -C ui checkpunct`).

## Release checklist

- `ui/version.h` -> `payload/mq_ui.build.json` -> `docs/releases/v<version>.md` must agree.
- `python3 tools/check-release.py --tag v<version>` validates version, static MIPS ELF/ABI, payload
  checksums and the tracked `ui/` source hash. `tools/package-release.py` runs it before packaging.
- Release workflow runs on `v*` tags and on `main` pushes that change `ui/version.h` or
  `payload/mq_ui.build.json`; have a verified matching payload before merging those.

OpenSpec planning artifacts live in `openspec/`; its skills are vendored under `.agents/skills/`.
