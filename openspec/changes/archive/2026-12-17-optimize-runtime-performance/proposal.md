# Proposal

## Why

The Disc has a 1.2 GHz dual-core Ingenic X2000, no GPU, and 120 MB RAM, so UI responsiveness, memory headroom, and battery life depend on software-rendering efficiency. Several paths still copy/allocate or redraw more than needed, and the documented MSA SIMD capability is not used. Targeted optimization should make the OS feel faster without changing behavior.

## What Changes

- Profile startup, screen entry, scrolling, artwork decoding/caching, database queries, and theme rendering to identify measurable hot paths.
- Reduce unnecessary allocations, copies, layout passes, full-screen invalidations, and repeated decoding; reuse geometry/artwork/caches as appropriate.
- Evaluate safe MSA SIMD use in CPU-heavy hot paths (build flags and/or targeted kernels) with ELF/ABI/static-linkage checks; only keep changes that show measurable gains and no correctness regressions.
- Keep animations and responsiveness; optimization must not be achieved by cutting required feedback or theme identity.
- Add/extend host benchmarks/diagnostics and record before/after measurements. Device claims require real-Disc validation.
- **Out of scope:** battery-life tuning (tracked separately), functional redesign, overclocking/DVFS (not exposed on this hardware), and changing stock player/audio behavior.
- **Requires real-Disc verification:** frame pacing, memory headroom, startup time, and interaction latency on the physical Disc.

## Capabilities

### New Capabilities
- `runtime-performance`: Responsive UI and bounded resource use on the X2000 software renderer.

### Modified Capabilities

## Impact

Affects `ui/*.c` hot paths, artwork/music database/cache code, `ui/lv_conf.h`, `ui/Makefile`, `ui/tools/build_device.py`, LVGL build configuration if needed, and tests/profiling tools.
