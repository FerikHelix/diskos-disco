# Tasks

## 1. Game core

- [ ] 1.1 Add a pure game-state module (formation, cannon, bullets, shields, lives, wave, score) with fixed pools; verify a host unit test replays a scripted wave deterministically
- [ ] 1.2 Cover edge reversal and descent, bullet hits, shield erosion, life loss, wave clear and game over; verify each case has a passing test

## 2. Canvas renderer

- [ ] 2.1 Add `ui/invaders.c` with a single 360x360 `lv_canvas`, fixed-step timer and 30 fps render; verify the canvas draws the formation, cannon, bullets and shields in a host render
- [ ] 2.2 Sample `TC()` roles for every game colour and keep the play field inside the round safe area; verify `make -C ui check-theme` passes

## 3. Input and lifecycle

- [ ] 3.1 Implement drag-to-move and tap-to-fire with a movement threshold and fire-rate limit; verify a host render distinguishes a drag from a tap
- [ ] 3.2 Pause the simulation on screen-off or app loss and resume without a time jump; verify no advance while paused
- [ ] 3.3 Confirm the game never sends player commands or changes volume; verify playback continues during a run

## 4. Registration and persistence

- [ ] 4.1 Add `APP_BUILTIN_INVADERS`, the `ui/apps.c` entry, `ui/appshelf.c` card, `ui/main.c` launch branch, `ui/roulette.c` landing action and `ui/Makefile` sources; verify All apps lists Space Invaders and Play opens it
- [ ] 4.2 Persist the best score in `/usr/data/invaders/scores.conf` with an atomic write; verify restart, signed-update and corrupt-file cases

## 5. Verification

- [ ] 5.1 Render landing, play, pause and game-over screens with a full formation and both bullet pools in light and dark variants; verify no clipping or bezel overlap
- [ ] 5.2 Measure frame pacing and touch latency on the real Disc with a full formation and several cleared waves; record the results and adjust the object/render budget if needed
- [ ] 5.3 Run `make -C ui CROSS= host-render`, `make -C ui check-theme` and `make -C ui/tests run`; verify all pass
- [ ] 5.4 Build the device binary with `ui/tools/build_device.py` and install through a signed SD update; verify the MIPS ELF/ABI checks and a real play session

## Workflow follow-up

- Archive the change after the device performance result and maintainer review are recorded.
