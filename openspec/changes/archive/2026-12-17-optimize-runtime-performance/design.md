# Design

## Context

The target is an Ingenic X2000 (2× XBurst II, ~1.2 GHz, MSA SIMD, no GPU/VPU/JPEG, 120 MB RAM) running LVGL 9.2.2 with a software renderer (`ui/lv_conf.h`, `ui/Makefile`, docs/HARDWARE.md). Existing code already uses partial rendering, cached artwork/workers, and `--gc-sections`, but hot paths still include full-screen invalidations, per-frame style changes, layout/text work, artwork decode/caching, and SQLite queries. The build uses `-Os`, static MIPS32r2/o32/FP64/NaN2008, with strict ABI checks in `ui/tools/build_device.py`.

## Goals / Non-Goals

**Goals:**
- Measurable improvement in responsiveness and bounded CPU/memory use on hot paths, with host tests and device validation.
- Evaluate MSA SIMD safely and keep it only if it measurably helps.

**Non-Goals:**
- Battery tuning (separate change), functional redesign, overclocking/DVFS, or changing audio/stock behavior.

## Decisions

- **Profile before changing**: use existing `DISKOS_PROFILE`/slow-frame logging and add targeted host/device microbenchmarks for startup, screen entry, list scroll, artwork decode/cache, and theme rendering. Record baseline and after numbers in the change notes.
- **Target low-risk wins first**: remove redundant style setters/layout calls, avoid rebuilding unchanged widgets/labels, reuse row/geometry/icon/art buffers, coalesce UI publications, and bound background work. Keep behavior/theme roles intact.
- **MSA evaluation as an experiment**: determine whether the pinned toolchain and LVGL build accept `-mmsa` / targeted MSA kernels; verify generated code/ABI and test visual output pixel-identically on host/reference where possible; benchmark the heaviest software paths (blend/scale/rotate/format conversion) on device. If no measurable gain or compatibility risk, leave disabled and document evidence. Alternative: stay scalar — acceptable if measured.
- **Guardrails**: no new allocations in animation/game frames where fixed pools suffice; avoid trading RAM past the 120 MB budget; preserve reproducibility (`FP_FLAGS`, file prefix maps, static linkage) and `build_device.py` checks; never weaken security/flash paths.

## Risks / Trade-offs

- [Optimizations change pixels/layout] → pixel/host render comparisons and behavior tests for affected screens.
- [MSA/compiler changes break ABI or stability] → keep changes behind build/test gates, validate ELF/static/ABI and stress-test on device; revert if unstable.
- [Host gains do not transfer to device] → treat host numbers as directional only; require real-Disc confirmation and record it.
- [Memory/CPU trade-off (caches grow)] → measure RAM and evict/bound caches explicitly.

## Migration Plan

No user data/settings migration. Each optimization can be reverted independently; MSA/build-flag experiment stays off unless proven.

## Open Questions

None affecting the spec; which hot paths yield worthwhile gains is determined by the profiling tasks.
