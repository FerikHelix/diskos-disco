# Tasks

## 1. Audit and render coverage

- [x] 1.1 Build the screen x theme x appearance x font-size x mirrored x state audit matrix and extend `host_render` scenes/tests for long Latin/CJK metadata, missing art, empty lists, disabled, error, and loading states (verify the render matrix runs and produces reviewable output). (`ui/tests/screen_audit_test.py` passes 722 renders across themes 6 and 8-15, dark/light, small/default/large fonts, mirrored Disco, long/CJK metadata, missing art, empty/long/disabled queues, Stats empty, Weather loading/error/long, BT off/scan and search states.)
- [x] 1.2 Record current oddities per screen/theme and define which are real bugs versus intentional masked/bezel design (verify audit notes list fixes vs documented exceptions). (`docs/SCREEN_AUDIT.md` records fixed round-safe layout/text/state issues and the intentional masked-list/curved-list/artwork exceptions.)

## 2. Layout fixes

- [x] 2.1 Fix round safe-area/bezel collisions for headers, status/navigation controls, and screen content across themes, including mirrored Disco (verify host render checks show no clipped critical controls). (Audit matrix passes with zero `ROUND_VIOLATION`; 261 rows are documented masked-list scroll rows; mirrored Disco scenes pass.)
- [x] 2.2 Fix long metadata/label handling: fit, wrap, ellipsis, or selected horizontal scroll; ensure no vertical label scrolling and keep actions reachable (verify render scenes with long titles/albums/artists/CJK pass). (`ASSERT_NO_VERTICAL=1` passes with no `VERTICAL` findings; long Latin/CJK and font-size scenes pass.)
- [x] 2.3 Fix missing-art, empty, disabled, loading, and error states plus secondary-screen/theme inconsistencies (Stats typography, file dialogs, Apps headers, Date & Time, Weather, etc.) so states are readable/actionable and not colour-only (verify render/state tests pass). (State scenes and theme render matrix pass; fixes span Stats, file/Apps headers, Date & Time, Weather, BT/Wi-Fi and theme layouts.)
- [x] 2.4 Preserve theme identities, saved IDs, option indices, and per-theme prefs; update `docs/DESIGN_SYSTEM.md` or theme notes for intentional exceptions (verify theme compatibility/compat tests and review pass). (`theme_compat_test.py` passes schema/fallback/rejection/round-trip; `docs/DESIGN_SYSTEM.md` links the audit and exception rules; saved IDs/preferences are unchanged.)

## 3. Verification

- [ ] 3.1 Run host render/theme/regression suites and record results separately (verify updated baselines pass). (Most host suites pass: `screen_audit_test.py`, `review_ui_test.py`, `theme_compat_test.py`, `host-render`, `check-theme`, unit tests. `theme_efficiency_test.py` and `zune_scroll_test.py` still mismatch committed baselines from pre-existing theme/Zune visual changes; intentional baseline review/update is required before this task is complete.)
- [ ] 3.2 Review key screens and all themes on a real Disc for bezel clearance, contrast, and clarity; record device results separately. (Blocked: requires physical Disc.)

## Workflow follow-up

- Archive the change after real-Disc verification and maintainer review.
