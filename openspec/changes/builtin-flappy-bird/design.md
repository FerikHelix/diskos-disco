# Design

## Context

Cat Dash (`ui/runner.c`) is the closest template: a built-in game that is an LVGL screen of
`mq_ui`, launched from the generic app landing page (`ui/roulette.c`), registered in `ui/apps.c`
and `ui/appshelf.c`, and exited through the normal screen navigation. Boomshine instead runs as a
separate framebuffer process (`mq_ui --boomshine`).

Flappy Bird is a single-player, mostly static scene, so the Cat Dash model is enough and keeps
theme roles, screen lifecycle and app registration consistent.

## Goals / Non-Goals

**Goals:**

- One small built-in screen with predictable frame pacing on the Disc.
- Launch, pause, exit and score persistence that match existing built-in apps.
- Theme-aware colours and a layout inside the round safe area.

**Non-Goals:**

- A separate installable app, network scores or audio.
- Online leaderboards or multiple game modes.
- A raw framebuffer renderer unless LVGL cannot hold the frame budget.

## Decisions

### LVGL screen, not a child framebuffer process

Reuse `runner.c`'s screen, timer and gesture patterns. Cat Dash already runs a moving scene at
20 ms ticks; Flappy's object count is lower. This avoids a second renderer, a second font set and
process lifecycle work.

Alternative: Boomshine's framebuffer loop. Rejected unless device measurement shows LVGL misses
the frame budget.

### Fixed-step simulation with a small object pool

Keep a fixed 20 ms simulation step, pre-create three or four pipe pairs and recycle them. Do not
allocate or lay out text per frame. Render only when the simulation advances.

### Tap to flap, existing navigation to leave

A press/release on the play field applies one flap; swipes do not. The run pauses when the screen
is off or the app loses the screen, and a game-over screen offers retry and exit. Exit uses the
existing app/screen navigation rather than a new global gesture.

### Persist only the best score

Write `/usr/data/flappy/scores.conf` atomically on game over when the best improves. A missing,
short or malformed file reads as zero; the next write repairs it. Avoid per-frame or per-point
writes to limit flash wear.

### Deterministic core behind the screen

Put gravity, pipe movement, collision and scoring in a small pure module with a seeded RNG so a
host test can replay a run without LVGL. The screen owns only objects, input and persistence.

## Risks / Trade-offs

- **Frame pacing on MIPS** → keep object count small and measure on device; fall back to a
  framebuffer renderer only if needed.
- **Touch latency** → apply the flap on release, matching Boomshine's tap behavior, and ignore
  swipes.
- **Theme contrast** → use `TC()` roles and test light/dark variants; never hard-code RGB.
- **Score corruption** → treat unreadable files as zero and rewrite atomically.
- **Screen-off timing** → pause the timer on screen-off and resume without a large delta jump.
- **Shared registration files** → `apps.c`, `appshelf.c`, `screens.h` and `main.c` are also touched
  by the Space Invaders change; apply the two changes sequentially to avoid conflicts.

## Migration Plan

No user-data migration. The app appears in All apps after the payload update. Removing it later
leaves the score file harmless.
