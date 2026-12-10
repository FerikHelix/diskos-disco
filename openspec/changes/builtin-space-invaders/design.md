# Design

## Context

Cat Dash (`ui/runner.c`) shows how a built-in game is registered and launched as an LVGL screen,
while Boomshine (`ui/boomshine/`) shows a raw 360x360 framebuffer loop. Space Invaders has a much
larger moving object count than Cat Dash: a 5x8 formation, shields, up to three player bullets and
several enemy bullets.

`LV_USE_CANVAS` is enabled in `ui/lv_conf.h`, and a 360x360 canvas costs about 518 KB at 32 bpp.

## Goals / Non-Goals

**Goals:**

- A built-in game that stays responsive with a full formation on the real Disc.
- Theme-aware colours and a layout inside the round safe area.
- Deterministic simulation and score persistence.
- Reuse the Cat Dash app registration and landing flow.

**Non-Goals:**

- A separate installable app, network play or audio.
- Sprite artwork or animation beyond simple vector shapes.
- A general-purpose game engine.

## Decisions

### One LVGL canvas, not dozens of LVGL objects

Draw the play field into a single `lv_canvas` buffer and invalidate it once per frame. A moving
formation dirties most of the screen anyway; 40+ moving objects would make LVGL recompute many
areas. The canvas keeps one object and a predictable frame budget.

Alternatives: raw framebuffer like Boomshine (fast, but loses LVGL screen lifecycle and theme
roles); individual LVGL objects (simple, but likely too slow on MIPS).

### Sample theme roles into the canvas

Read `TC()` colours once per screen/theme change and use them for the buffer fill, aliens, cannon,
bullets and shields. Do not hard-code RGB. The landing page and HUD stay normal LVGL labels with
`TF()` fonts.

### Fixed-step simulation with fixed pools

Use a 20 ms simulation tick and render at 30 fps. Keep the formation in a static array, player
bullets in three slots, enemy bullets in four, and shields as a byte grid. No allocation during
play.

### Touch: drag moves, tap fires

A horizontal drag maps the cannon position; a tap with little movement fires. Limit one player
bullet per short interval and ignore a drag release as a shot. This avoids the common "drag then
accidental fire" problem on a small round screen.

### Wave progression and difficulty

A wave ends when the formation is empty. Each new wave starts faster; formation speed also rises as
aliens are destroyed. Three lives per run. Tune the caps on the device rather than guessing.

### Persist only the best score

Write `/usr/data/invaders/scores.conf` atomically on game over when the best improves. A missing,
short or malformed file reads as zero. Do not write per hit or per frame.

## Risks / Trade-offs

- **Canvas memory and draw cost** → 518 KB is acceptable in 120 MB; measure frame time with a full
  formation; reduce the buffer to 16-bit or lower the render rate if needed.
- **Touch ambiguity** → classify drag vs tap with a movement threshold and time; test on device.
- **Theme contrast** → sample `TC()` roles and test light/dark; never hard-code colours.
- **Difficulty tuning** → device-test wave speeds and bullet rates; keep caps configurable in one
  place.
- **Score corruption** → atomic write and zero fallback.
- **Shared registration files** → Flappy Bird touches the same `apps.c`, `appshelf.c`, `screens.h`,
  `main.c`; apply the changes sequentially.

## Migration Plan

No user-data migration. The app appears in All apps after the payload update. Removing it later
leaves the score file harmless.

## Open Questions

- Exact wave speed and bullet cadence are tuned after the first real-device run; they do not change
  the specs or task breakdown.
