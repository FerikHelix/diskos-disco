# Tasks

## 1. Game core

- [x] 1.1 Add a pure game-state module (bird, pipes, score, collision, difficulty) with a seeded RNG; verify a host unit test replays a scripted run deterministically. (`ui/flappy_core.c`; `ui/tests/flappy_core_test` replays a scripted run and compares all state.)
- [x] 1.2 Cover collision with a pipe, ground and ceiling, and score increments on pipe passes; verify each case has a passing unit test. (`flappy_core_test` covers ceiling, ground, pipe collision, pipe-pass score, pause, and difficulty cap.)

## 2. Screen and input

- [x] 2.1 Add `ui/flappy.c` with the landing page and play screen, modelled on `ui/runner.c`; verify `make -C ui CROSS= host-render` opens the screen. (`ui/flappy.c`; `games_test.py` renders landing/play/pause/game-over scenes and `host-render` builds.)
- [x] 2.2 Implement tap-to-flap with swipe rejection, game-over retry/exit and the paused state; verify touch and exit behavior in a host render. (`games-test` real-pointer run rejects horizontal swipe, flaps on tap, pauses on panel-off, retries and exits.)

## 3. Registration

- [x] 3.1 Add `APP_BUILTIN_FLAPPY`, the `ui/apps.c` entry, `ui/appshelf.c` card, `ui/main.c` launch branch and `ui/Makefile` sources; verify All apps lists Flappy Bird and Play opens it. (Registration present in all five files; `games_test.py` verifies All apps paging lists Flappy Bird, the Apps picker card exists, and launch -> landing -> Play opens the screen.)
- [x] 3.2 Route the landing action through `ui/roulette.c`; verify the generic landing page shows the correct title, tagline and Play label. (`ui/roulette.c` routes `APP_BUILTIN_FLAPPY`; `games_test.py` asserts landing title, tagline and Play label.)

## 4. Persistence and power

- [x] 4.1 Persist the best score in `/usr/data/flappy/scores.conf` with an atomic write; verify restart, signed-update and corrupt-file cases. (`score_store.c` writes temp + fsync + rename and repairs corrupt/truncated files; `score_store_test` covers missing, save/reload, corrupt/negative/garbage recovery. `/usr/data` persistence across the signed update is exercised by the device task 6.3.)
- [x] 4.2 Pause the simulation on screen-off and app loss, and resume without a time jump; verify no physics advance while paused. (`games-test` verifies screen-off pause leaves bird position unchanged and wake resumes; the tick pauses when `screen_current()` leaves Flappy and clamps elapsed time on resume.)
- [x] 4.3 Confirm the game never sends player commands or changes volume; verify playback continues during a run. (`games-test` asserts player send, seek and volume counters are unchanged across landing/play/pause/retry/exit.)

## 5. Visual verification

- [x] 5.1 Use `TC()` colour roles only and keep every element inside the round safe area; verify `make -C ui check-theme` passes. (`check-theme` passes; `games-test` scene audit asserts vertical/round controls with no violations.)
- [x] 5.2 Render the landing, run, pause and game-over screens in light and dark variants with long scores; verify no clipping or bezel overlap. (`games_test.py` renders all four states for 7 theme families x dark/light with long score `123456` and audits the scene.)

## 6. Integration

- [x] 6.1 Run `make -C ui CROSS= host-render`, `make -C ui check-theme` and `make -C ui/tests run`; verify all pass. (Host: all three pass, plus `games_test.py` 112 game render scenes + 4 pointer runs.)
- [x] 6.2 Build the device binary with `ui/tools/build_device.py`; verify the MIPS ELF/ABI checks pass. (Built with the official `toolchain-gcc11.2` Linux x86_64 archive after SHA-256 verification; `build_device.py` asserted static MIPS32r2/o32/FP64/NaN2008 for `mq_ui`, `diskos-artdec` and `diskos-bootprobe`. Candidate at `/tmp/opencode/device-out`, `mq_ui` sha256 `22972d733d5318184f976b8e89b70d153be609657352354250bcf8c687810bf6`, 10,271,248 bytes; `visual_approval` remains pending.)
- [ ] 6.3 Install through a signed SD update and play a run on the real Disc; record frame pacing, touch response and playback coexistence. (Blocked: requires physical Disc and signed SD update.)

## Workflow follow-up

- Archive the change after the device result and maintainer review are recorded.
