# Tasks

## 1. Audit and shared hit geometry

- [x] 1.1 Inventory every interactive control per theme (volume arc/slider/pill, seek line/arc, EQ/QS sliders, buttons, rim controls) with current effective hit dimensions and gesture overlaps; record the audit and any planned exceptions. (Host audit recorded in `docs/TOUCH_AUDIT.md`: per-theme volume/seek geometry, shared QS/slider/button controls, keyboard/rim/list exceptions, and the 44 px minimum.)
- [x] 1.2 Add shared hit-test/padding helpers and update press-time ownership predicates in `ui/main.c` to use the same geometry, including mirrored Disco (verify host hit-test tests for normal and mirrored layouts). (`ui/touch.c`/`ui/touch.h`; `ui/main.c` ownership latches plus `dhome_owns_point`, `simple_owns_point`, `null_owns_point` and `ui_np_seek_*` use the shared helpers; `touch-test` with `DISCO_SIDE=1` and `TOUCH_ARC=1` passes.)

## 2. Control fixes

- [x] 2.1 Expand effective hit areas for volume overlays and progress line/arc across Disco, Null, Squash, Braun/Braun 2.0, Zune, Graphite, Ring/Stone variants without changing visuals (verify host geometry tests report >=44 px effective areas). (Host touch matrix passes presets 6 and 8-15 in both variants; `touch_obj_min_check` checks volume/QS arcs and sliders at >=44 px; seek bands are 44-92 px thick. Vendored `lv_arc.c` advanced-hittest drag fix is needed for the expanded arc band; maintainer sign-off on that patch is still pending.)
- [x] 2.2 Normalize drag capture/release/press-lost handling so drags outside visual bounds still track and commit and do not trigger navigation (verify host event tests simulate press, move off control, release, and press-lost). (`touch-test` passes volume drag-off, explicit press-lost, Disco/Squash home seek drag outside the visual control, and Now Playing captured drag with no navigation.)
- [x] 2.3 Ensure expanded regions do not block back/Home/Quick Settings swipes, list scrolling, or adjacent controls; update documented exceptions if any (verify gesture arbitration tests cover competing zones). (Ownership predicates keep top-edge QS and edge zones outside expanded line/arc bands; gesture/review/render suites pass; curved-list, rim-strip and keyboard exceptions are documented in `docs/TOUCH_AUDIT.md`.)

## 3. Verification

- [x] 3.1 Run host hit-test/gesture tests and theme build checks; record results separately (verify tests and `check-theme` pass). (Host: `TOUCH_TEST=1 ZNP_PATH=/tmp/opencode/touch.flac host-render` touch-test passed 18 preset/variant runs plus mirrored Disco 2 variants, Disco/Squash Arc 4 runs, and mirrored Disco Arc 2 variants; `make -C ui check-theme` passed; `motion-test`, `power-test`, `review_ui_test.py`, `screen_audit_test.py` and `games_test.py` passed. Real-Disc results remain under 3.2.)
- [ ] 3.2 Validate volume, seek, slider, and small-button touch feel on a real Disc across every theme and mirrored layout, checking edge/bezel interaction; record device results separately. (Blocked: requires physical Disc; no host result substitutes.)

## Workflow follow-up

- Archive the change after real-Disc verification and maintainer review are recorded.
