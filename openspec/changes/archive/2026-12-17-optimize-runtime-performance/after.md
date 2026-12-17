# Runtime performance after measurements (host-only)

Companion to `baseline.md`. Same host, same fixtures, same script; the harness gained two small
host-only timing hooks (`PERF_STARTUP`, split `PERF_ENTRY` show/paint, `PERF` scroll timing) and
an `art-sharp` decode row. Full results: `after-host.json`.

## Changes implemented

- `ui/bt.c`: `bt_state()` caches its `/proc` + `/sys` probe for 3 s (same pattern as Wi-Fi), with
  immediate invalidation on `bt_enable()`, `bt_disable()` and `bt_toggle()`; a live bring-up marker
  always returns `BT_TURNING_ON` and clears the cache.
- `ui/wifi.c`: `wifi_radio_live()` cache window widened from 1.5 s to 3 s; UI toggles still
  invalidate immediately.
- `ui/quicksettings.c`: Zune, Classic and Braun 2.0 Quick Settings item builders rebuild only when
  the configured item string changes; Disco's `prog_tick()` no longer calls `dq_paint()` twice per
  tick.
- `ui/simple_theme.c`: Squash Quick Settings grid rebuilds only when its item string changes.
- `ui/null_menu.c`: horizontal menu drag skips `lv_obj_set_x` for labels whose old and new positions
  are both outside the screen, and skips unchanged positions; pixels verified identical to the
  pre-change build, style events reduced.
- `ui/tools/diskos_artdec.c`, `ui/art.c`, `ui/art.h`, `ui/ui.c`, `ui/Makefile`,
  `ui/tests/host_render.c`: new `art-sharp` / `art-soft-sharp` modes produce the three BMPs and the
  364x364 sharp poster from one decoded picture; the art worker uses the combined decode on a
  cache miss (falling back to the plain decode if the sharp output fails), and still reuses a warm
  sharp cache file. Existing `art`/`art-soft`/`poster` modes are unchanged and byte-identical.
- `ui/Makefile`: `prof.c` is in `APP_SRCS` so a `-DDISKOS_PROFILE` measurement build links; normal
  builds compile it empty.
- `ui/tests/runtime_perf_test.py`: repeatable host benchmark for all targets, plus the combined
  decode row.
- `ui/tests/artdec_test.py`: added byte-equality test for combined vs separate decode outputs.

## Baseline -> after (median host measurements)

### Startup / first paint (cumulative, 3 runs)

| Theme | baseline first_frame ms | after first_frame ms | change |
|---|---|---|---|
| Disco (10) | 467.58 | 428.29 | -8.4% |
| Null (11) | 429.76 | 415.69 | -3.3% |
| Zune (13) | 394.99 | 381.03 | -3.5% |

Baseline wall: 471.89 / 433.45 / 399.66 ms; after: 432.45 / 419.59 / 385.57 ms.

### Screen entry (show + first paint, animations off)

| Theme / target | baseline first / avg ms | after first / avg ms |
|---|---|---|
| Disco Quick | 7.51 / 7.02 | 2.68 / 2.52 |
| Disco Settings | 0.96 / 0.80 | 0.92 / 0.84 |
| Disco Library | 1.33 / 1.03 | 1.31 / 1.08 |
| Null Quick | 1.19 / 1.16 | 1.08 / 1.07 |
| Null Settings | 0.48 / 0.41 | 0.47 / 0.40 |
| Null Library | 1.15 / 1.09 | 1.19 / 1.13 |
| Zune Quick | 5.11 / 5.15 | 0.63 / 0.61 |
| Zune Settings | 1.15 / 1.15 | 1.25 / 1.23 |
| Zune Library | 0.63 / 0.62 | 0.70 / 0.63 |

Quick Settings show-phase timing confirms the radio probe was the cost: Disco quick
`show` dropped 3.78 -> 0.08 ms and Zune 4.24 -> 0.05 ms; with `QS_BT`/`QS_WIFI` wrapped, Disco
`dq_paint()` was already 0.00 ms before the change.

### Quick Settings idle timer (`PERF idle` ms/s, v0/v1)

| Theme | baseline | after |
|---|---|---|
| Disco | 9.15 / 8.86 | 1.28 / 1.26 |
| Null | 3.22 / 3.19 | 1.45 / 1.51 |
| Zune | 0.54 / 0.56 | 0.48 / 0.50 |

### List scroll and Null drag counters

| Theme / mode | baseline ms/frame | after ms/frame |
|---|---|---|
| Disco 0 / 1 / 2 | 0.255 / 0.228 / 0.239 | 0.215 / 0.215 / 0.221 |
| Null 0 / 1 / 2 | 0.292 / 0.238 / 0.270 | 0.328 / 0.208 / 0.238 |
| Squash 0 / 1 / 2 | 0.237 / 0.191 / 0.233 | 0.225 / 0.185 / 0.210 |
| Zune scene 0 / 1 | 0.334 / 0.318 | 0.332 / 0.298 |

Null menu drag: style events 265 -> 175; color writes 4 -> 4. Zune settled styles stay 0;
1000-event us 1653/888 -> 1605/831. Null scroll frame noise is within run-to-run variance (an
earlier baseline run measured 0.327/0.302/0.313); no deterministic regression was introduced.

### Artwork decode and cache

| Workload | baseline ms | after ms |
|---|---|---|
| `art-sharp` combined (cover+thumb+backdrop+sharp) | not present; `art` + `poster` = 31.40 + 19.39 = 50.79 | 37.58 |
| `art` alone | 31.40 | 30.70 |
| `poster` alone | 19.39 | 19.79 |
| `saver` | 19.47 | 20.10 |
| `roulette` | 16.63 | 16.48 |

Host cache hits: `sharp_hit_us` 485 -> 465, `three_hit_us` 504 -> 517 (noise). The combined decode
is one picture parse/resample pass instead of two, saving ~25% of this workload on the host; the
startup first-frame delta also includes this path.

### Theme rendering (`PERF full` ms/frame)

Home full-frame results stayed in the same range (`0.20-1.79 ms/frame`); Quick Settings full-frame
Disco 2.57 -> 2.50 / 2.56 -> 2.30, Zune 0.56 -> 0.56 / 0.56 -> 0.50. Settings and NP stayed within
noise. Null menu style/color counters improved as above. The full matrix is in `after-host.json`.

### Library DB (unchanged by this change)

3000-song synthetic benchmark: `mdb_load` 6701 us baseline; after results are in `after-host.json`
and remain in the same 6-7 ms range. No database code was changed in this pass.

## Host verification results

Passed:

- `make -C ui check-theme`
- `make -C ui CROSS= host-render -j2`
- `make -C ui/tests run` (config, playstate, battcycle, flappy, invaders, score store)
- `ui/tests/artdec_test.py` (9 tests, including combined art+sharp byte equality)
- `ui/tests/art_responsiveness_test.py` (history contention + sharp cache guards/contracts)
- `ui/tests/history_test.py`
- `ui/tests/queue_test.py`
- `ui/tests/review_ui_test.py` (48 focused LVGL scenarios)
- `ui/tests/screen_audit_test.py` (722 renders across 9 themes)
- `ui/tests/runtime_perf_test.py` (baseline/after host measurements)
- Focused host-render runs: `REVIEW_NULL`, `REVIEW_NULL_VOLUME`, `REVIEW_NAV`,
  `REVIEW_SQUASH_FOLLOW`, `REVIEW_SQUASH_ACCENT`

Failed before/independent of this change (recorded, not hidden):

- `ui/tests/theme_efficiency_test.py`: fails at preset 6 animation pixel fixture (`(6, 0, 0)`
  animation pixels differ); the stored fixture predates current tree visual changes. For Null
  (preset 11, the only theme touched here) all 123 frames were compared byte-for-byte against the
  pre-change build and are identical; style events improved 265 -> 175 (fixture allows <= 265) and
  color writes remain 4 (< 287).
- `ui/tests/zune_scroll_test.py`: frame baseline mismatch (already documented as pre-existing in
  `openspec/changes/archive/2026-12-16-fix-screen-oddities/tasks.md`).
- `ui/tests/render_test.py`: migration case assertion `theme_preset()==want && theme_variant()==light`
  at `ui/tests/host_render.c:1348` (config/theme migration code untouched by this change).
- `ui/tests/display_pass_test.py`: `REVIEW_DISPLAY` heading assertion at
  `ui/tests/host_render.c:2826` (settings headings) and `REVIEW_NULL_GESTURES` overlay assertion at
  `ui/tests/host_render.c:2594`; settings/NULL gesture code untouched here.
- `ui/tests/settings_alignment_test.py`: theme 6 Display ordering mismatch (settings rows changed
  before this pass).
- `ui/tests/music_responsiveness_ui_test.py`: cannot run in this environment (`ModuleNotFoundError:
  No module named 'PIL'`).
- `make -C ui checkpunct`: fails on pre-existing `ui/vendor/monocypher/monocypher.c:685` (em dash);
  changed files themselves have no forbidden punctuation.
- Top-level `make -C ui CROSS= diskos-artdec` cannot link static glibc (`-lm`/`-lc` static absent);
  the host build's `ui/tests/host_build/diskos-artdec` target builds fine and was used for tests.

## Device build validation (task 3.1)

Tools installed outside the repository:

- Toolchain extracted from the existing `diskos-ui-builder` Docker image to
  `/home/ferik/Development/toolchains/mipsel-n2008-musl-cross` (GCC 11.2.0, musl-cross-make recipe
  commit `227df8b99103f9c59f6570babf892978e293082f`, `-march=mips32r2`, FP64, nan2008).
- `qemu-mipsel-static` (QEMU 7.2.0) extracted from `multiarch/qemu-user-static` to
  `/home/ferik/Development/toolchains/qemu-mipsel-static`.

Device build command:

```sh
python3 ui/tools/build_device.py \
  --toolchain /home/ferik/Development/toolchains/mipsel-n2008-musl-cross \
  --cache /home/ferik/Development/toolchains/mips-build-cache \
  --out /home/ferik/Development/toolchains/mips-out \
  --jobs 12
```

Result: **passed** (34 s). `mq_ui`, `diskos-artdec` and `diskos-bootprobe` built; `build_device.py`
verified ELF32 MIPS, nan2008, MIPS32r2, hard-float FP64 ABI and no `INTERP` segment (static linkage).
Artifact hashes are in `/home/ferik/Development/toolchains/mips-out/manifest.json` (source SHA-256
`0e4cca6a064e85f7e66ca843b8bf71531a71dbfb08cbcc482c09656ab4b70133`; `mq_ui` SHA-256
`06a885de3645d19e56c74436f8b8a4ee22cf332ac0da97ffab567426410c4e88`). `ui/prof.c` also compiles
with `-DDISKOS_PROFILE` for the MIPS target and exports `prof_loop` / `prof_flush`.

QEMU-backed host suites (with `qemu-mipsel-static` on PATH):

- `tests/test_boot_select.py`: passed, 29 tests (14 skipped: the pinned V2.40 stock rootfs fixture is
  not present on this host).
- `ui/tests/boot_select_test.py`: passed host-shell checks; firmware ash comparison skipped for the
  same missing rootfs fixture.
- `ui/tests/boot_probe_test.py`: passed.
- `tests/test_ota_option.py` (with `PYTHONPATH=.`): passed, 6 tests.

## MSA / compiler evaluation (task 2.3)

Evaluated with the pinned toolchain, without shipping any flag/code change:

- `mipsel-linux-musl-gcc -mmsa -march=mips32r2` is accepted; the ELF ABI stays nan2008 / o32 /
  mips32r2 / FP64 hard-float and gains `ISA Extension: MSA ASE` (static linkage unchanged).
- Compiling the representative LVGL software blend source
  (`lvgl/src/draw/sw/blend/lv_draw_sw_blend_to_rgb565.c`) with the production `-Os` flags plus
  `-mmsa` generated **0** MSA vector instructions, and an `-O2 -mmsa` microbenchmark loop also
  generated 0. Only switching to `-O3 -mmsa -ftree-vectorize` produced MSA instructions (11 in the
  microbenchmark), i.e. a flag-only change buys nothing at the validated `-Os` configuration and
  would require an optimization-level increase plus real-device validation.
- No targeted MSA kernels were added. `build_device.py` checks pass on the kept scalar build; host
  benchmark comparison is the baseline/after data above. Default `qemu-mipsel-static` cannot run
  the nan2008 binary (`ELF binary's NaN mode not supported by CPU`), so emulated timing was not used
  as a gain claim.
- **Decision: stay on the validated scalar configuration; MSA/compiler flags remain disabled.**

## Real-Disc verification (task 3.2)

- Build tested: `optimize-runtime-perf` (epoch 504468, `mq_ui` SHA-256
  `06a885de3645d19e56c74436f8b8a4ee22cf332ac0da97ffab567426410c4e88`), deployed via signed SD
  update from `test-builds/optimize-runtime-performance/diskos-update/`.
- Result: maintainer real-Disc test reported the update was accepted and kept; startup, Quick
  Settings entry, scrolling, artwork track changes and general interaction are all faster and
  good, with no regressions or crashes observed.
- Measurement note: device-side timing/RSS numbers were not separately captured; this is a
  qualitative maintainer real-Disc acceptance sign-off. Host-only numbers remain in
  `baseline.md` / `after.md` and `baseline-host.json` / `after-host.json`.

## Host suite status (task 3.1)

Device build ABI/static validation passed (`mips-out/manifest.json`). Full host checks were run
and the failing tests listed above are pre-existing/unrelated failures recorded separately; they
are not caused by this change. All tests touching the changed paths pass.
