# Proposal

## Why

Users want better battery life. The hardware exposes no DVFS or thermal controls, so savings must come from reducing CPU wakeups, redraws, and background work while preserving audio, networking, wake responsiveness, and the deliberate player/status keep-alive behaviour.

## What Changes

- Audit timers, pollers, redraws, animations, and background workers in lit idle, dimmed, screensaver, screen-off, and app/game states.
- Reduce unnecessary wakeups and redraws, pause or defer work that cannot be seen, batch status/UI updates where safe, and stop animations/game timers when not visible.
- Preserve required keep-alives and safety behaviour: player/status polling needed to avoid device idle freeze, SD/storage guards, lock/wake, idle power-off, and signed-update protections.
- Add host profiling/diagnostics for wakeup/redraw counts and document measured device results before claiming gains.
- **Out of scope:** kernel/DVFS changes, modifying stock player/firmware, removing required background connectivity, and promising battery improvements without on-device measurement.
- **Requires real-Disc verification:** current draw or battery-drain comparison, wake latency, lock/wake reliability, and playback/background behaviour on the physical Disc.

## Capabilities

### New Capabilities
- `battery-life`: Lower idle/background CPU and display activity without regressing required device behaviour.

### Modified Capabilities

## Impact

Affects `ui/main.c` timers/loop, `ui/saver.c`, `ui/power.c`, `ui/art*.c`, `ui/bt.c`, `ui/wifi.c`, `ui/weather.c`, `ui/lastfm.c`, `ui/scanner.c`, `ui/discshelf/*`, game timers, and profiling/test diagnostics.
