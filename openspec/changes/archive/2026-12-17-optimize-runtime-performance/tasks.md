# Tasks

## 1. Profiling and baselines

- [x] 1.1 Capture baseline measurements for startup/first paint, screen entry, list scroll, artwork decode/cache, library DB access, and theme rendering using host profiling plus device diagnostics where available; record environment and results.
- [x] 1.2 Identify target hot paths and define acceptance measurements/tests for each (verify baseline report lists each target and its measurement method).

## 2. Hot-path optimization

- [x] 2.1 Reduce redundant allocations/copies/layout passes/style updates/full-screen invalidations on visible hot paths and bound cache/worker memory (verify host behavior tests and before/after measurements).
- [x] 2.2 Improve artwork/database/list/theme hot paths with reuse/batching/eviction while preserving behavior (verify relevant host tests and render comparisons).
- [x] 2.3 Evaluate MSA/compiler options for software rendering hot paths; keep only changes that pass MIPS ABI/static-linkage/visual checks and show measurable gains, otherwise document and leave disabled (verify `build_device.py` checks and benchmark comparison).

## 3. Verification

- [x] 3.1 Run full host checks (`check-theme`, UI/DB/art/render tests) and device build ABI/static validation; record host results separately (verify all pass).
- [x] 3.2 Measure startup, scrolling, screen entry, memory headroom, and interaction latency on a real Disc against baseline; record device results separately and reject regressions.

## Workflow follow-up

- Archive the change after real-Disc verification and maintainer review.
