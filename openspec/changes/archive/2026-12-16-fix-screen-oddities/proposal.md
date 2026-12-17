# Proposal

## Why

The round 360×360 display exposes clipping, overflow, misalignment, and small layout oddities that differ by theme, appearance, and metadata length. Users have reported headers truncated by the bezel, long labels that do not fit, and inconsistent empty/error states. These should be fixed systematically rather than patched one screenshot at a time.

## What Changes

- Audit every screen, theme, light/dark variant, palette variant, font size, and mirrored layout at 360×360 with long metadata, missing artwork, empty lists, disabled items, and error states.
- Fix clipping/overflow against the round bezel, keep text/controls clear of theme navigation, enforce horizontal-fit/truncation/selected horizontal scroll (never vertical label scrolling), and make loading/empty/disabled/error states readable and actionable without relying on colour alone.
- Preserve theme identities, saved setting IDs, option indices, and per-theme styling.
- Add/extend host render regression coverage for the audited screens and document any intentional exceptions.
- **Out of scope:** redesigning themes, adding new screens/features, and changing functional workflows.
- **Requires real-Disc verification:** final layout, contrast, and bezel clearance on the physical panel across key screens and themes.

## Capabilities

### New Capabilities
- `screen-layout`: Round-screen layout correctness, metadata fitting, and state clarity across themes.

### Modified Capabilities

## Impact

Affects theme/layout code across `ui/*.c` (including `ui/theme_kit.c`, `ui/disco*.c`, `ui/null_theme.c`, `ui/simple_theme.c`, `ui/classic.c`, `ui/braun*.c`, `ui/zune*.c`, `ui/library.c`, `ui/settings.c`, `ui/apps*.c`, `ui/books.c`, `ui/lyrics.c`, `ui/weather.c`, `ui/wifi.c`, `ui/bt.c`), host render tests, and `docs/DESIGN_SYSTEM.md`.
