# Design

## Context

`docs/DESIGN_SYSTEM.md` requires ≥44×44 px effective touch areas but notes not all controls meet it. Current examples: Music seek line hit band is 36 px tall (`ui/disco_home.c`), the rim arc hit ring is 36 px, the Disco/Null volume arc bands are ~12 px/3 px with small `ext_click_area` values (`ui/ui.c`, `ui/null_theme.c`, `ui/simple_theme.c`), and `ui/main.c` decides gesture ownership from narrow predicates (`dhome_owns_point`, `simple_owns_point`, `null_owns_point`, `sleep_touch`). Enlarging visuals is not allowed because theme layouts are intentional. The touch panel is single-finger and edge/gesture arbitration is centralized in `main.c`.

## Goals / Non-Goals

**Goals:**
- Effective touch geometry ≥44×44 px for controls, especially volume and seek drag controls, with predictable drag capture.
- Keep visual design and gesture navigation working across themes and mirrored layouts.

**Non-Goals:**
- Redesigning controls or adding new gestures; changing touch panel driver/calibration.

## Decisions

- **Invisible hit padding via LVGL hit-testing**: use `lv_obj_set_ext_click_area`/dedicated transparent hit layers and `LV_EVENT_HIT_TEST`/`LV_OBJ_FLAG_ADV_HITTEST` to expand hit bands around arcs, lines, and sliders. For arc-shaped controls, expand the radial band/angle span around the visible arc rather than capturing the entire screen; for sliders/lines, guarantee at least 44 px perpendicular thickness. Keep the visual objects untouched.
- **Mirror ownership predicates**: update the press-time ownership checks in `ui/main.c` (`dhome_owns_point`, `simple_owns_point`, `null_owns_point`, `sleep_touch`) to use the same geometry helpers as the controls so an expanded target is not stolen by swipe detection and does not block legitimate edge swipes outside the control.
- **Consistent drag state machine**: controls capture press → pressing → released/press-lost; updates are throttled as today; release/press-lost always commits pending values; leaving the visual bounds continues tracking while finger is down. Avoid double-triggering navigation on release.
- **Audit and tests**: build a per-theme/control inventory (volume arc/slider/pill, seek line/arc, EQ sliders, QS controls, list buttons) with measured hit dimensions; add host tests around hit-test geometry and gesture arbitration (including mirrored Disco) and update the design/exception list when a control cannot meet 44 px without overlap.

## Risks / Trade-offs

- [Expanded targets overlap neighbours or block scrolling] → resolve foreground control precedence, keep hit bands bounded, test overlapping zones and list scrolling on host and device.
- [Rim arcs near bezel become too broad] → use radial/angle-aware hit tests and keep top-edge Quick Settings and edge swipe zones reachable.
- [Regression on one theme's volume/seek variant] → enumerate every theme-specific implementation (Disco, Braun/Braun 2.0, Zune, Null, Squash, Graphite, Ring/Stone) and test each host/device variation.

## Migration Plan

No settings/data migration. Behavior change is immediate for existing themes; rollback reverts hit-test/ownership changes.

## Open Questions

None affecting the spec; exact hit-padding values are tuned on device while meeting the 44 px minimum or documenting a justified exception.
