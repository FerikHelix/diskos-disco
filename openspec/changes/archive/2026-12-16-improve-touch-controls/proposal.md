# Proposal

## Why

Several theme controls are hard to touch or drag reliably on the capacitive round screen. The design rules already call for at least 44×44 px effective touch areas, but the volume overlay, Music seek line/arc, sliders, and other small controls still have narrow bands or are interrupted by navigation gestures.

## What Changes

- Audit every interactive control across all themes and screens for effective touch area, hit testing, drag capture, and gesture conflicts.
- Enlarge invisible hit regions for the volume overlay arc/slider, Music progress line and rim arc, sliders, rim controls, and small buttons without changing their visual size or theme identity.
- Make drag start/track/release and press-lost handling consistent so fingers sliding off a control still commit the value safely and are not stolen by back/Apps/Quick Settings swipes.
- Add host hit-test/event tests for representative theme controls and document intentional exceptions.
- **Out of scope:** visual redesigns, changing theme identities or saved setting IDs, and adding new gestures/features.
- **Requires real-Disc verification:** touch feel and drag accuracy on the physical round panel, including left/right mirrored layouts and all theme volume/seek variants.

## Capabilities

### New Capabilities
- `touch-controls`: Consistent, comfortable touch targets and drag handling across theme controls.

### Modified Capabilities

## Impact

Affects shared touch handling in `ui/main.c` and `ui/ui.c`, volume/seek implementations in `ui/disco_home.c`, `ui/null_theme.c`, `ui/simple_theme.c`, `ui/braun*.c`, `ui/classic.c`, `ui/zune*.c`, `ui/quicksettings.c`, `ui/colorpick.c`, `ui/eqcustom.c`, and tests/host diagnostics.
