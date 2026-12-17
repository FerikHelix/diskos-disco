# Proposal

## Why

The Disc already ships built-in games (Boomshine, Cat Dash), and the app shelf is the natural home
for a small tap-to-flap game. A Flappy Bird-style game fits the round 360x360 screen, needs no new
dependencies, and gives the device another short-session activity without touching playback.

## What Changes

- Add a built-in Flappy Bird-style game as an LVGL screen of `mq_ui`, following the Cat Dash
  integration pattern.
- Add a landing page and an All apps entry, launchable from the app shelf and shortcuts.
- Tap to flap; gravity, pipes, collision, score and a gradually increasing difficulty.
- Persist the best score across restarts and signed updates.
- Pause on screen-off and restore cleanly; never interrupt stock playback.
- Use theme colour roles and keep all play inside the round safe area.

## Capabilities

### New Capabilities

- `games/flappy-bird`: the built-in game's launch, controls, scoring and persistence behavior.

### Modified Capabilities

- None.

## Impact

- New `ui/flappy.c` (or `ui/games/flappy.c`) and a landing page.
- `ui/apps.c`, `ui/appshelf.c`, `ui/screens.h`, `ui/main.c` and `ui/Makefile` registration.
- A score file under `/usr/data/flappy/` and a small persistence helper.
- `ui/tests/` host checks, host renders, `check-theme` and real-device verification.
- No audio, network, boot-chain or installer changes.
