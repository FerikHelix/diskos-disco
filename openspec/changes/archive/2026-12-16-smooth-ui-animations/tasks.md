# Tasks

## 1. Motion audit and shared helpers

- [x] 1.1 Audit all animation/transition call sites and define shared timing/easing tokens plus replacement/concurrency/completion rules in `anim.c`/`anim.h` (verify host tests cover token/helper behaviour). (`anim.c`/`anim.h`: ANIM_SPEED/ANIM_EASE tokens, `anim_token_*` generation-safe lifecycle, concurrency cap and diagnostics; `motion-test` passes for speed/ease, cancel/replace/stale-completion, concurrency fallback and diagnostics.)
- [x] 1.2 Unify screen push/pop/zoom/rest-state transitions in `screenmgr.c` with cancellation/generation-safe callbacks so interrupted transitions cannot hide/show the wrong root (verify host transition tests for rapid push/pop/back/forward). (`screenmgr.c` uses `anim_token_slide/scrim`, transition generation and rest normalization; `motion-test` passes 24 rapid push/pop/back/forward cycles and residual hidden/rest checks.)

## 2. Overlay and theme motion

- [x] 2.1 Migrate or align direct `lv_anim_*` call sites (Shade, Null volume/QS, Zune/Squash, Immersive/lyrics, volume/toast/popups, saver) with the shared lifecycle rules while preserving intentional theme motion (verify host tests for interruption, completion, and cleanup). (Shade, Null QS/volume/controls, Squash/Disco controls, Immersive/fullscreen art, Zune saver and volume/shade popups now use token lifecycle; remaining direct `lv_anim_*` sites are isolated/infinite theme spinners or local cleanups; `review_ui_test.py` 48 scenarios and `motion-test` pass.)
- [x] 2.2 Reduce avoidable redraw/resampling during motion (single moving panel, cheap scrim, hidden-object timer stop, concurrency fallback) and ensure slow-frame diagnostics capture regressions (verify host frame/transition diagnostics and build checks). (Hidden scroll labels stop animation via `lv_label.c` + `screenmgr.c` visibility refresh; token concurrency fallback snaps to end; slow-frame log includes transition/gen; `motion-test` and `review_ui_test.py` pass. Vendored `lv_label.c` and `lv_arc.c` patches still need maintainer sign-off.)

## 3. Verification

- [x] 3.1 Run host animation/transition tests, render checks, and `check-theme`; record results separately (verify all pass with no visible rest-state regressions). (Host: `motion-test` presets 8-15 passed; `review_ui_test.py` passed 48 scenarios; `make -C ui check-theme`, `make -C ui CROSS= host-render`, `make -C ui/tests run`, `screen_audit_test.py` and `games_test.py` passed. Real-Disc review remains 3.2.)
- [ ] 3.2 Review transitions, popups, volume/shade, and heavy-screen navigation on a real Disc across themes; verify smoothness and input responsiveness and record device results separately. (Blocked: requires physical Disc.)

## Workflow follow-up

- Archive the change after real-Disc verification and maintainer review.
