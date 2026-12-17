# Tasks

## 1. Wakeup and timer inventory

- [x] 1.1 Inventory every LVGL timer, worker/poller, animation loop, and redraw trigger with its screen/state/feature requirements; classify as required keep-alive, visibility-gated, or deferrable (verify inventory covers all `lv_timer_create`/worker sites and records rationale). (`docs/POWER_AUDIT.md` lists all 141 production `lv_timer_create` sites and 40 production `pthread_create` sites with KEEP/VIS/DEF classification, plus redraw/sleep triggers and the keep-alive allowlist.)
- [x] 1.2 Add host wakeup/redraw diagnostic instrumentation for lit idle, dim, saver, screen-off, and hidden-screen scenarios (verify scripted host runs report timer callback and redraw counts). (Host `power-test` emits `POWER_DIAG`, `POWER_SAVED` and `POWER_REDRAW` for lit Home, lit/hidden Quick Settings, saver/dim idle and screen-off, with callback/redraw counts; true backlight dim levels remain device-side.)

## 2. Reduce unnecessary activity

- [x] 2.1 Pause/slow/coalesce hidden or nonessential timers, animations, games, and background polls by visibility and state while resuming promptly on screen/feature activation (verify host diagnostics show reduced wakeups/redraws with tests for resume behaviour). (`power_sched` watches persistent feature timers; hidden scroll-label animations stop; Flappy/Invaders/Cat Dash tick timers pause/resume; `power-test` presets 8-15 pass with pause/resume counts and screen-off callback reduction.)
- [x] 2.2 Preserve required keep-alives and safety paths (screen-off player/status poll, SD quiesce/drain/sync, lock/wake, idle power-off, network/audio/update) with explicit documented allowlist and tests (verify contract tests cover each preserved path). (`docs/POWER_AUDIT.md` and `ui_power_is_keepalive_name()` document the allowlist; `power-test` asserts all 14 allowlisted names; `ui/tests/idle_shutdown_test.py` (19 cases) and `tests/test_sd_guards.py` pass.)

## 3. Verification

- [x] 3.1 Run host diagnostics and relevant UI/storage/power tests; record host results separately (verify tests pass and wakeup counts are reported). (Host: `power-test` presets 8-15 passed with `POWER_DIAG`/`POWER_SAVED`/`POWER_REDRAW`; `make -C ui/tests run`, `make -C ui check-theme`, `motion-test`, `touch-test` matrix, `review_ui_test.py`, `screen_audit_test.py`, `games_test.py`, `idle_shutdown_test.py` and `test_sd_guards.py` passed. Device results are recorded separately under 3.2.)
- [ ] 3.2 Measure a repeatable battery/current and wake-latency scenario on a real Disc against the baseline for screen-off playback, dim/saver idle, and lit static home; verify no lock/wake/SD/network regressions and record device results separately. (Blocked: requires physical Disc.)

## Measurement status

**Theoretical / host-diagnostics only; real-Disc battery measurement deferred (maintainer
decision, 2026-12-17).** Host wakeup/redraw diagnostics and the light/saver/game timer gating
pass, but task 3.2 stays open and **no battery-drain or wake-latency improvement is claimed**.
`openspec/specs/battery-life/spec.md` still requires on-device measurement before any battery
gain is asserted.

## Workflow follow-up

- Change archived with 3.2 open/unverified (host-only scope). Do not claim battery improvement
  without completing the on-device measurement.
