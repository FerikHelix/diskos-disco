# Runtime performance baseline (host-only)

## Status and scope

This report captures the baseline required by tasks 1.1 and 1.2 against the current `dev` tree.

- **Host measurements are real and reproducible** with `python3 ui/tests/runtime_perf_test.py`.
- **Device measurements are NOT captured.** This environment has no physical Disc, no MIPS
  toolchain and no `qemu-mipsel-static`. Real-Disc startup, frame pacing, interaction latency and
  memory headroom remain unverified and are required by task 3.2 before completion.
- `ui/prof.c` (`-DDISKOS_PROFILE`) is now listed in `APP_SRCS` so the existing device diagnostic
  can actually link in a measurement build; it compiles to an empty object in normal builds.

## Environment

| Field | Value |
|---|---|
| Host | Linux 7.3.7-1-default x86_64, 12 CPUs |
| Compiler | cc (SUSE Linux) 16.2.1 20261106 |
| Python | 3.13.18 |
| Git HEAD | `e22579e8da8b579d18a75972fd3fa45d8f219f7c` (`dev`, dirty worktree) |
| host-render SHA-256 | `4b3f6938138e6ccb2fce026ff36d452caeabf78f6ee453607aff243b6f4c08b7` |
| diskos-artdec SHA-256 | `04b86a6da08e1fe9e4ca27d5bcd288f3858ad265359fb8738c12ca7ed8612a6e` |
| Art fixture | 64x64 PNG, SHA-256 `b998f033fe494d4304682fcfef7c1848ec1db7538bb4ad00b820358858861d07` |
| Decode fixture | 1024x1024 gradient PNG, 812642 bytes, SHA-256 `e84d9c1a0ccfc3417ea6f112d05720265f1881ab4406e416d5b02b3528b777fb` |

Full machine-readable results: `baseline-host.json` in this directory.

## How to rerun

```sh
make -C ui CROSS= host-render -j2
python3 ui/tests/runtime_perf_test.py --json-out /tmp/after-host.json
```

The script builds small temporary C harnesses against `ui/musicdb.c`, `ui/artcache.c`, `ui/art.c`
and `ui/sqlite3.c` (same approach as the existing behavior tests) and otherwise drives the real
`host-render` LVGL executable. It never touches device files.

## Measured baseline (host-only, directional)

### Startup and first paint

Median of 3 `host-render preview-home` runs, phases cumulative from process start. The
`screen_show` phase includes waiting for the initial artwork worker.

| Theme | wall ms | theme ms | screens_init ms | screen_show cumulative ms | first_frame cumulative ms |
|---|---|---|---|---|---|
| Disco (10) | 471.89 | 0.53 | 52.57 | 396.57 | 467.58 |
| Null (11) | 433.45 | 0.51 | 28.70 | 354.67 | 429.76 |
| Zune (13) | 399.66 | 0.60 | 47.55 | 385.14 | 394.99 |

### Screen entry (show + first paint, animations off)

Median of 3 runs, 10 entries per target after returning Home; `first` is entry 1, `avg` is entries
2-10.

| Theme | quick first/avg ms | settings first/avg ms | library first/avg ms |
|---|---|---|---|
| Disco (10) | 7.51 / 7.02 | 0.96 / 0.80 | 1.33 / 1.03 |
| Null (11) | 1.19 / 1.16 | 0.48 / 0.41 | 1.15 / 1.09 |
| Zune (13) | 5.11 / 5.15 | 1.15 / 1.15 | 0.63 / 0.62 |

### List scrolling

`theme_scroll_audit` render+update per scroll frame, and Zune curved dial `SETTLED` 1000-event
scroll callback cost.

| Theme / mode | ms/frame | settled styles / us per 1000 events |
|---|---|---|
| Disco mode 0 / 1 / 2 | 0.255 / 0.228 / 0.239 | - |
| Null mode 0 / 1 / 2 | 0.292 / 0.238 / 0.270 | Null menu drag: 265 style events, 4 color writes |
| Squash mode 0 / 1 / 2 | 0.237 / 0.191 / 0.233 | - |
| Zune scene 0 / 1 | 0.334 / 0.318 | scene 0: 0 / 1653 us; scene 1: 0 / 888 us |

### Artwork decode and cache

`diskos-artdec` median of 5 runs on the 1024x1024 PNG; cache hit median of 50 iterations in a
temporary SD root.

| Workload | Result |
|---|---|
| decode `art` (cover + thumb + blurred backdrop) | 31.40 ms |
| decode `poster` (364x364 BGRA) | 19.39 ms |
| decode `saver` (360x360 BGRA) | 19.47 ms |
| decode `roulette` (224x224 BGRA) | 16.63 ms |
| cache `artcache_get_sharp` hit | 485 us |
| cache three-file `artcache_get` hit | 504 us |
| host artwork apply (`DISKOS_PERF`) | 8-11 ms (Disco/Zune/Ring), 0-1 ms (Null/Squash) |

### Library database (3000 synthetic songs, 300 artists, 30 albums, 12 genres)

`mdb_load` and cold group builds are one call; warm group builds are averaged over 1000 calls;
path lookup averaged over 100 calls.

| Workload | Result |
|---|---|
| `mdb_load` | 6701 us |
| `mdb_artists` cold / warm | 1065 us / 1 us |
| `mdb_albums` cold / warm | 479 us / 0 us |
| `mdb_genres` cold / warm | 360 us / 0 us |
| `mdb_song_id_by_path` scan / with `SONG(PATH)` index | 15 us / 15 us |

### Theme rendering (`host-render PERF`)

Full-screen redraw cost over 40 frames and idle timer cost over 200 simulated idle seconds, single
run per case (host noise is visible in sub-ms cases). Home matrix:

| Theme (v0/v1) | full ms/frame | idle ms/s |
|---|---|---|
| 6 Stone | 1.79 / 1.75 | 0.00 / 0.00 |
| 8 Ring | 1.62 / 1.71 | 0.00 / 0.00 |
| 9 Braun | 1.00 / 0.99 | 1.00 / 1.02 |
| 10 Disco | 1.55 / 1.54 | 0.00 / 0.00 |
| 11 Null | 0.91 / 0.87 | 0.15 / 0.15 |
| 12 Squash | 1.45 / 1.57 | 1.47 / 1.49 |
| 13 Zune | 0.21 / 0.21 | 0.00 / 0.00 |

Other screens for presets 10/11/13 (v0; v1 similar):

| Theme/page | full ms/frame | idle ms/s |
|---|---|---|
| Disco NP / Quick / Settings | 1.61 / 2.57 / 0.65 | 0.00 / 9.15 / 0.00 |
| Null NP / Quick / Settings | 0.92 / 1.31 / 0.19 | 0.15 / 3.22 / 0.18 |
| Zune NP / Quick / Settings | 1.10 / 0.56 / 0.19 | 0.00 / 0.54 / 0.00 |

## Identified hot paths and acceptance measurements (task 1.2)

Every candidate must record the same workload before/after with the same script/environment and
must keep all existing host behavior/pixel tests passing.

| Target | Baseline measurement | Acceptance measurement / test | Observed candidate hot path |
|---|---|---|---|
| Startup / first paint | `startup` block above | No median regression beyond host noise (target: <= 10%); phase deltas shown; real Disc startup in task 3.2 | `screens_init` 29-53 ms host; artwork wait dominates first paint (decode `art` 31 ms + `poster` 19 ms = two decodes per track on a miss) |
| Screen entry | `screen_entry` block | No median regression beyond host noise; pixel/render tests unchanged; Quick Settings is the clear outlier | `quicksettings_build()` rebuilds the whole QS tree on every entry: 5-7 ms host for Disco/Zune vs ~1 ms Null/Settings |
| List scroll | `list_scroll` block | No regression > 10% in `row_ms_frame`; Zune `SETTLED` styles stay 0; existing `zune_scroll_test.py` and `theme_efficiency_test.py` pixel/counter baselines unchanged; real Disc frame pacing in 3.2 | Null menu drag reports 265 style events/60 frames; Zune settled callbacks ~0.9-1.7 ms / 1000 events host; per-frame scroll render 0.19-0.33 ms |
| Artwork decode/cache | `artwork.decode` and `artwork.cache` | No regression > 10% in decode/cache medians; `artdec_test.py`, `art_responsiveness_test.py`, `music_responsiveness_ui_test.py` pass; device decode/apply latency in 3.2 | `art` mode (cover/thumb/backdrop) is 31 ms host; cache hits ~0.5 ms; worker currently performs `art` AND `poster` decodes separately when sharp cache misses |
| Library DB | `library_db` block | No regression > 10%; `db_read_test.c`, `queue_test.py`, `history_async_test.c`, `art_responsiveness_test.py` pass; device load/list-open in 3.2 | `mdb_load` 6.7 ms host for 3000 songs; artist/genre/album group cache builds 0.36-1.07 ms cold; path lookup ~15 us scan (host too small to see index gain) |
| Theme rendering | `theme_rendering` matrix and `list_scroll` counters | No regression > 10% in `full_ms_frame` / `idle_ms_s`; Null menu style/color events non-increasing; `theme_efficiency_test.py`, `render_test.py`, `display_pass_test.py`, `make -C ui check-theme` pass; device checks in 3.2 | Disco/Null Quick idle timers 9.15/3.22 ms/s host; Disco full frame 1.5-2.6 ms; Null palette drag style churn |
| Memory headroom | not measured on host (no reliable proxy in current harness) | Device RSS/headroom recorded in task 3.2; no cache growth beyond documented bounds | n/a (device-only until a host RSS harness is added) |

## Notes / pre-existing failures

- `ui/prof.c` was not part of `APP_SRCS`; adding it makes the existing `-DDISKOS_PROFILE`
  measurement hooks link without changing normal builds.
- Host numbers are directional only: the device is a 1.2 GHz MIPS32r2 Ingenic X2000 with a
  software renderer, so ratios and allocations matter more than absolute host milliseconds.
- No device claims are made from this report.
