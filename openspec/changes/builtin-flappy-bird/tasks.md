# Tasks

## 1. Game core

- [ ] 1.1 Add a pure game-state module (bird, pipes, score, collision, difficulty) with a seeded RNG; verify a host unit test replays a scripted run deterministically
- [ ] 1.2 Cover collision with a pipe, ground and ceiling, and score increments on pipe passes; verify each case has a passing unit test

## 2. Screen and input

- [ ] 2.1 Add `ui/flappy.c` with the landing page and play screen, modelled on `ui/runner.c`; verify `make -C ui CROSS= host-render` opens the screen
- [ ] 2.2 Implement tap-to-flap with swipe rejection, game-over retry/exit and the paused state; verify touch and exit behavior in a host render

## 3. Registration

- [ ] 3.1 Add `APP_BUILTIN_FLAPPY`, the `ui/apps.c` entry, `ui/appshelf.c` card, `ui/main.c` launch branch and `ui/Makefile` sources; verify All apps lists Flappy Bird and Play opens it
- [ ] 3.2 Route the landing action through `ui/roulette.c`; verify the generic landing page shows the correct title, tagline and Play label

## 4. Persistence and power

- [ ] 4.1 Persist the best score in `/usr/data/flappy/scores.conf` with an atomic write; verify restart, signed-update and corrupt-file cases
- [ ] 4.2 Pause the simulation on screen-off and app loss, and resume without a time jump; verify no physics advance while paused
- [ ] 4.3 Confirm the game never sends player commands or changes volume; verify playback continues during a run

## 5. Visual verification

- [ ] 5.1 Use `TC()` colour roles only and keep every element inside the round safe area; verify `make -C ui check-theme` passes
- [ ] 5.2 Render the landing, run, pause and game-over screens in light and dark variants with long scores; verify no clipping or bezel overlap

## 6. Integration

- [ ] 6.1 Run `make -C ui CROSS= host-render`, `make -C ui check-theme` and `make -C ui/tests run`; verify all pass
- [ ] 6.2 Build the device binary with `ui/tools/build_device.py`; verify the MIPS ELF/ABI checks pass
- [ ] 6.3 Install through a signed SD update and play a run on the real Disc; record frame pacing, touch response and playback coexistence

## Workflow follow-up

- Archive the change after the device result and maintainer review are recorded.
