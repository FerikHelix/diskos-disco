# Design

## Context

Shared motion helpers live in `ui/anim.c`/`anim.h` (spring/ease-out helpers and a cubic ease-out `start_expo`, concurrency caps, panel hairline/scrim/slide/zoom/arc). `ui/screenmgr.c` runs slide transitions with fixed per-theme durations and scrim, while `npshade.c`, `null_theme.c`, `ui.c` (volume/lyrics/immersive), `disco_home.c`, `quicksettings.c`, and theme modules call `lv_anim_*` directly. Main loop pacing varies 5 ms/30 ms and `LV_DEF_REFR_PERIOD` is 33 ms on the software renderer. Some direct animation paths overlap or duplicate easing/completion logic.

## Goals / Non-Goals

**Goals:**
- One coherent motion vocabulary/timing policy with explicit theme overrides and interrupt-safe cleanup.
- Smoother transitions/popups/volume/shade on the software renderer, verified by tests and device review.

**Non-Goals:**
- GPU/external animation libraries, new visual effects, or removing feedback/animations wholesale.

## Decisions

- **Central motion tokens and path policy** in `anim.h/c`: named durations/easings (fast/base/slow, standard/emphasis/exit) and one helper for replace/cap/complete semantics. Theme policies can select durations/curves but share lifecycle rules. Keep existing `anim_*` APIs where practical to limit churn.
- **Unify transition ownership in `screenmgr.c`**: ensure any new transition cancels prior animations, normalizes both/all roots to rest state, tracks completion callbacks by generation/target, and never lets a stale callback hide a newly shown screen. Apply the same cancel/reset discipline to overlays/panels that animate on layer top.
- **Avoid avoidable redraw work**: prefer translating one panel over a static background, cheap scrim opacity changes, and object opacity/translate over full-screen resampling where visually equivalent; ensure hidden objects stop animating; respect the animation concurrency cap and immediate end-state fallback.
- **Audit direct `lv_anim_*` sites** (shade, Null volume/QS, Zune, Squash, immersive, caver, toast/volume) to use the shared helpers or match lifecycle/cancellation rules; retain intentional theme motion differences.
- **Diagnostics/tests**: reuse slow-frame logging (`main.c` profiler), add host tests for interrupted transitions, rest-state normalization, concurrency fallback, and callback safety; add optional host frame-time measurement for representative transitions.

## Risks / Trade-offs

- [Changes alter familiar feel or theme identity] → keep durations/curves theme-aware, review on device and host renders, only change what is measurably janky or inconsistent.
- [Interruption bugs leave screens hidden/overlaid] → enforce generation-checked completion callbacks and idempotent rest helpers; test rapid push/pop/overlay sequences.
- [Software renderer cannot hit target smoothness] → optimize what is drawn/blitted per frame rather than cutting feedback; measure on device and document results.

## Migration Plan

No data migration. Rollback reverts anim/screenmgr call-site changes.

## Open Questions

None affecting the spec; specific duration/easing values are tuned during host/device review within the defined tokens.
