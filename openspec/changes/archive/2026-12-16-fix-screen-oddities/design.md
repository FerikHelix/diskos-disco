# Design

## Context

All themes target a 360×360 display with a round bezel visible and have distinct layouts/typography (`docs/DESIGN_SYSTEM.md`). Host rendering exists (`ui/tests/host_render.c`, `render_test.py`, theme-specific render scripts) and many screen modules set label widths/long modes individually. Reported oddities include long metadata/headers near the bezel, clipped two-column values, missing artwork/empty states, and theme/secondary-screen inconsistencies; CJK glyph coverage is handled by a separate change but layout fitting must work for CJK too.

## Goals / Non-Goals

**Goals:**
- Catch and fix clipping, overlap, bezel collisions, unreadable states, and inconsistent spacing across all screens/themes without redesigning identities.
- Leave a repeatable render-audit matrix and documented intentional exceptions.

**Non-Goals:**
- New screens/features, theme redesigns, changing navigation structure or saved setting IDs.

## Decisions

- **Audit matrix first**: enumerate screen × theme × light/dark/palette × font-size × mirrored × state (normal, long metadata, missing art, empty, disabled, error/loading). Extend `host_render` scenes/tests to cover long Latin/CJK titles, long artist/album, empty lists, missing covers, and offline/error messages; use image comparisons/review to catch regressions.
- **Shared text-fitting policy**: prefer fit/wrap, then ellipsis, then selected horizontal scroll; never vertical label scrolling (bundled LVGL `DISKOS_LABEL_VSCROLL 0`). Add helpers where repeated label setup causes clipping, but keep theme-specific widths/layouts where they are intentional.
- **Fix by category**: (1) round safe-area/bezel clearance for headers/controls, (2) long metadata and headers, (3) two-column/title rows and card layouts, (4) missing-art/empty/error/disabled states, (5) secondary screens (stats, file dialogs, apps headers, Date & Time, Weather) and mirrored layouts. Preserve `TC`/`TF` roles and `kit_keep` exceptions.
- **Document exceptions**: anything visually intentional that appears clipped (e.g., masked artwork at bezel) is recorded in the design/design-system notes and covered by render baselines so it is not re-flagged.

## Risks / Trade-offs

- [Changing layout erodes theme character] → keep fixes minimal per theme, run theme render reviews with maintainers, preserve theme IDs/roles.
- [Host renders differ from panel] → use host matrix for coverage and confirm bezel/contrast on a real Disc; record device screenshots/notes.
- [Large scope hides regressions] → work category by category with render baselines; keep unrelated functional code untouched.

## Migration Plan

No data/settings migration. Rollback reverts layout changes; render baselines updated with the change.

## Open Questions

None affecting the spec; the audit may find additional screens/issues within the same categories and should fix/document them under this change.
