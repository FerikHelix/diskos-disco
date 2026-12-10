# Proposal

## Why

Space Invaders is a natural fit for the Disc's round screen and short play sessions, and the
built-in app framework already supports games. A fixed-shooter adds variety next to Boomshine and
Cat Dash without new dependencies, network access or audio changes.

## What Changes

- Add a built-in Space Invaders-style game as a screen of `mq_ui`.
- Drag horizontally to move the cannon; tap to fire; clear each formation to advance a wave.
- Aliens, player and enemy bullets, destructible shields, lives, score and increasing wave speed.
- Persist the best score across restarts and signed updates.
- Pause on screen-off, keep stock playback untouched, and stay inside the round safe area.
- Render through a single LVGL canvas buffer so the object count does not overload the screen.

## Capabilities

### New Capabilities

- `games/space-invaders`: the built-in game's launch, controls, wave rules, scoring and
  persistence behavior.

### Modified Capabilities

- None.

## Impact

- New `ui/invaders.c` (or `ui/games/invaders.c`) with a canvas renderer and landing page.
- `ui/apps.c`, `ui/appshelf.c`, `ui/screens.h`, `ui/main.c` and `ui/Makefile` registration.
- A score file under `/usr/data/invaders/` and a small persistence helper.
- Host tests, host renders, `check-theme`, frame-pacing measurement and real-device verification.
- Shared registration files with the Flappy Bird change; the two are applied sequentially.
