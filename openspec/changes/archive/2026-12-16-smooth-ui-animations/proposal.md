# Proposal

## Why

Screen transitions, popups, volume/shade motion, and theme animations do not feel equally smooth across screens and themes. Some paths use separate timing/easing rules or redraw expensive layers during animation on the ~30 fps software renderer. A coherent motion system should feel seamless without sacrificing responsiveness.

## What Changes

- Consolidate shared motion timing/easing tokens and transition helpers in `anim.c`/`screenmgr.c`, while preserving theme-specific motion where it is part of the identity.
- Fix interrupted transitions, stale animation callbacks, rest-state normalization, and overlap/flicker when navigating quickly.
- Reduce avoidable full-screen redraws and animation work during slides/popups/volume/shade motion, and keep frame pacing responsive on the software renderer.
- Audit press, popup, toast, page, zoom, volume, shade, and saver animations for consistent start/end behaviour and completed callbacks.
- Add host animation/transition tests and slow-frame diagnostics; document intentional theme differences.
- **Out of scope:** adding GPU/hardware acceleration, complex new effects, or removing animations solely to improve benchmark numbers.
- **Requires real-Disc verification:** visual smoothness, frame pacing, and input responsiveness on the physical Disc.

## Capabilities

### New Capabilities
- `ui-motion`: Coherent, interrupt-safe animation and transition behaviour across themes and screens.

### Modified Capabilities

## Impact

Affects `ui/anim.c`, `ui/anim.h`, `ui/screenmgr.c`, main-loop pacing in `ui/main.c`, and animation call sites in `ui/ui.c`, `ui/disco_home.c`, `ui/npshade.c`, `ui/quicksettings.c`, `ui/null_theme.c`, `ui/simple_theme.c`, `ui/braun*.c`, `ui/zune*.c`, `ui/saver.c`, plus host tests/profiling.
