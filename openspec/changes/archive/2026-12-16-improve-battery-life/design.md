# Design

## Context

The Disc has no exposed DVFS/thermal controls; power reduction comes from display/CPU activity and wakeups (docs/HARDWARE.md). `ui/main.c` already sleeps on a wake pipe/poll and uses a 200 ms deep-idle cadence when the panel is off, but many LVGL timers/workers remain registered (clock 10 s, status 3 s deliberate keep-alive, weather 1 s, lyrics 500 ms, Last.fm 1 s, scanner 500 ms, storage 100 ms/1 s, art poll 120 ms, book 400 ms, home progress 1 s, saver/game timers, radio polls, etc.). Some are visibility-gated; others wake even when hidden. Screen-off behavior must preserve the deliberate status/player keep-alive to avoid a documented device idle-freeze, plus SD/lock/safety paths.

## Goals / Non-Goals

**Goals:**
- Reduce unnecessary wakeups/redraws and background work in lit-idle, dim, saver, screen-off, and hidden-screen states.
- Preserve required keep-alives, responsiveness, and safety contracts; measure on real hardware.

**Non-Goals:**
- Kernel/DVFS changes, modifying stock player/firmware, removing required connectivity, or claiming battery gains without device measurement.

## Decisions

- **Timer/wakeup inventory**: map each `lv_timer_create`/worker/poller to visibility and state requirements; classify as required keep-alive, state-dependent, or deferrable. Gate pause/resume by screen visibility, `bl_state`/`ui_display_is_off()`, and active feature state rather than only relying on the main loop's sleep cap.
- **Pause/slow/batch rules**: pause hidden animation/game/overlay timers; slow or coalesce nonessential polls when the screen is off or no relevant feature is active; avoid redraws when content is unchanged; stop infinite animations when invisible. Keep user-facing interactions responsive when lit and wake/lock immediate.
- **Explicit allowlist for keep-alives**: document why status/player polling during screen-off and storage checks remain active; preserve `polls_set_paused` interaction, SD quiesce/drain/sync, idle power-off, lock-on-timeout, and temperature notices. Do not disable safety guards to save power.
- **Measurement**: extend host diagnostics to count timer callbacks/wakeups/frames over scripted idle/off scenarios; on device measure current/battery over a fixed repeatable scenario (screen off with local playback, dim/saver idle, lit static home) against baseline. Record results and keep wake-latency checks.

## Risks / Trade-offs

- [Disabling a keep-alive triggers device idle-freeze or missed wake] → classify carefully, test screen-off playback/lock/wake and status updates on real Disc; keep the known required poll unchanged unless device-verified.
- [Slower polling hurts feature freshness] → gate by visibility/feature state and resume promptly on wake/screen entry; test radios/weather/lyrics/storage.
- [Battery measurements noisy] → fixed test conditions/state-of-charge and repeated runs; record uncertainty and separate host vs device results.

## Migration Plan

No data/settings migration. Changes are runtime scheduling changes and can be reverted per timer/work group.

## Open Questions

None affecting the spec; which background jobs can be deferred safely is resolved by the inventory and device tests.
