# Tasks

## 1. Game core

- [x] 1.1 Add a pure game-state module (formation, cannon, bullets, shields, lives, wave, score) with fixed pools; verify a host unit test replays a scripted wave deterministically. (`ui/invaders_core.c`; `ui/tests/invaders_core_test` replays a scripted wave and compares all state.)
- [x] 1.2 Cover edge reversal and descent, bullet hits, shield erosion, life loss, wave clear and game over; verify each case has a passing test. (`invaders_core_test` covers edge reversal/descent, player bullet hit, shield erosion, cannon hit/life loss/game over, wave clear/speed-up, fire limit and fixed pools.)

## 2. Canvas renderer

- [x] 2.1 Add `ui/invaders.c` with a single 360x360 `lv_canvas`, fixed-step timer and 30 fps render; verify the canvas draws the formation, cannon, bullets and shields in a host render. (`ui/invaders.c` uses a 360x360 canvas, 10 ms simulation tick, 33 ms render accumulator; `games_test.py` renders play scenes with full formation, shields and both bullet pools.)
- [x] 2.2 Sample `TC()` roles for every game colour and keep the play field inside the round safe area; verify `make -C ui check-theme` passes. (`check-theme` passes; scene audit checks vertical/round controls with no violations.)

## 3. Input and lifecycle

- [x] 3.1 Implement drag-to-move and tap-to-fire with a movement threshold and fire-rate limit; verify a host render distinguishes a drag from a tap. (`games-test` real-pointer run verifies tap adds a player bullet, drag moves the cannon to the dragged x, and fire cooldown limits shots.)
- [x] 3.2 Pause the simulation on screen-off or app loss and resume without a time jump; verify no advance while paused. (`games-test` verifies panel-off pause state and wake resume with clamped elapsed time; the tick also pauses if the active screen leaves Space Invaders.)
- [x] 3.3 Confirm the game never sends player commands or changes volume; verify playback continues during a run. (`games-test` asserts player send, seek and volume counters are unchanged across landing/play/pause/retry/exit.)

## 4. Registration and persistence

- [x] 4.1 Add `APP_BUILTIN_INVADERS`, the `ui/apps.c` entry, `ui/appshelf.c` card, `ui/main.c` launch branch, `ui/roulette.c` landing action and `ui/Makefile` sources; verify All apps lists Space Invaders and Play opens it. (Registration present in all six files; `games_test.py` verifies All apps paging lists Space Invaders, the Apps picker card exists, and launch -> landing -> Play opens the screen.)
- [x] 4.2 Persist the best score in `/usr/data/invaders/scores.conf` with an atomic write; verify restart, signed-update and corrupt-file cases. (`score_store.c` writes temp + fsync + rename and repairs corrupt/truncated files; `score_store_test` covers missing, save/reload, corrupt/negative/garbage recovery. `/usr/data` persistence across the signed update is exercised by device task 5.4.)

## 5. Verification

- [x] 5.1 Render landing, play, pause and game-over screens with a full formation and both bullet pools in light and dark variants; verify no clipping or bezel overlap. (`games_test.py` renders all states across 7 theme families x dark/light with full formation and both bullet pools, and audits vertical/round controls.)
- [ ] 5.2 Measure frame pacing and touch latency on the real Disc with a full formation and several cleared waves; record the results and adjust the object/render budget if needed. (Blocked: requires physical Disc.)
- [x] 5.3 Run `make -C ui CROSS= host-render`, `make -C ui check-theme` and `make -C ui/tests run`; verify all pass. (Host: all three pass, plus `games_test.py` 112 game render scenes + 4 pointer runs.)
- [ ] 5.4 Build the device binary with `ui/tools/build_device.py` and install through a signed SD update; verify the MIPS ELF/ABI checks and a real play session. (Device build and MIPS ELF/ABI checks passed: candidate at `/tmp/opencode/device-out`, `mq_ui` sha256 `22972d733d5318184f976b8e89b70d153be609657352354250bcf8c687810bf6`; signed SD install and real play session remain blocked on physical Disc.)

## Workflow follow-up

- Archive the change after the device performance result and maintainer review are recorded.
