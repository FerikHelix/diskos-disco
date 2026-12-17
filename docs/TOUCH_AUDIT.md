# Touch target audit

This inventory records the effective touch geometry for the round panel controls.
Visual sizes are unchanged; `ui/touch.c` enlarges invisible hit areas and supplies
the same geometry to press-time gesture ownership.

Gate: `TOUCH_TEST=1 ZNP_PATH=<track> host-render <preset> <variant> touch-test`
for presets 6 and 8-15, both appearance variants, mirrored Disco (`DISCO_SIDE=1`)
and Disco's Arc progress (`TOUCH_ARC=1`). The run also exercises drag-off-control
release, explicit press-lost, QS controls and the 44 px geometry helpers.

## Shared geometry

`ui/touch.h` defines `UI_TOUCH_MIN` (44 px) and these helpers:

- `ui_touch_pad_for_rect`: half of the shortfall on the narrower axis, rounded up.
- `ui_touch_pad_for_arc`: half of the shortfall against the arc's main width.
- `ui_touch_min_rect` / `ui_touch_min_arc`: apply that padding with
  `lv_obj_set_ext_click_area`.
- `ui_touch_box_hit`, `ui_touch_circle_hit`, `ui_touch_ring_hit`,
  `ui_touch_arc_band_hit`: shared predicates for controls and gesture ownership.

`ui/main.c` keeps the press-time ownership latches (`seek_touch`, `sleep_touch`,
and the theme predicates) on these helpers so an expanded target is not stolen by
swipe detection. `ui/lvgl/src/widgets/arc/lv_arc.c` starts an advanced-hittest arc
drag on any press already accepted by its hit test; otherwise the stock radial
threshold created dead zones inside an expanded arc band.

## Per-theme control inventory

| Preset | Volume overlay | Music seek | Ownership / exceptions |
| --- | --- | --- | --- |
| 6 Stone | Shared rim arc: 12 px visible band, `ADV_HITTEST`, `ui_touch_min_arc` gives 16 px padding (44 px effective). | Shared Now Playing ring/band in `ui/ui.c`: 34 px grab half-band (68 px thick), 48 px wander half-band; poster arc uses the same band. | `ui/main.c` `sleep_touch` latch owns the active volume overlay; Now Playing seek uses `ui_np_seek_press/move/release` with captured drag release. |
| 8 Ring | Shared rim arc, same 44 px effective band. | Shared ring/band: 68 px grab band (84 px around the round ring in the compact layout where configured). | Same shared ownership; top 40 px remains the Quick Settings zone. |
| 9 Braun | Shared rim arc styled as a 40 px scale band; `ui_touch_min_arc` adds 2 px per side (44 px). | Shared ring/band, 68 px grab band. | Same shared ownership; volume drag commits on release/press-lost and tap outside closes. |
| 10 Disco | Shared rim arc (segmented visual fill), 12 px main arc, 16 px expanded padding (44 px). | Linear progress: 300 x 44 px hit band at y=194 (`UL_Y-20`); Arc shape: 44 px thick hit ring, 280 degree span, top 40 px excluded. `dhome_owns_point` mirrors the same boxes/ring and arc angles for `disco_side=1`. | `g_gz` gesture field has an advanced hit test that rejects points on the Arc ring, so arc dragging and gesture swipes do not steal each other. Mirrored `UL_X` and arc start angle (`220` vs `40`) mirror ownership with the controls. |
| 11 Null | Horizontal 236 x 3 px slider; `ui_touch_min_rect` adds 21 px vertically (45 px effective). The panel band owns y=135..225. | 236 x 44 px transparent hit box (`seek`), with the visible 3 px line centred inside; dragged off-box still commits. | `null_owns_point` uses the same band and seek box; controls mode 1 uses the gesture zone without stealing its own swipes. Volume overlay band is latched by `sleep_touch`. |
| 12 Squash | Bottom-cap arc: 5 px visible band, 20 px expanded padding (45 px effective), with the whole sheet clickable to dismiss. | Linear progress uses the Disco-family 300 x 44 px hit band at y=245 (`SIMPLE_SEEK_Y-20`); Arc shape uses `PA_A0=135`, span 270, 44 px hit ring. | `simple_owns_point` uses `ui_touch_circle_hit` for the launcher hub and returns ownership while the volume overlay or launcher panel is active; progress line/arc ownership is shared with `dhome_owns_point`. |
| 13 Zune | Shared rim arc, 12 px main arc, 16 px expanded padding (44 px). | Full-rim circular seek: 46 px grab half-band (92 px thick), 70 px wander half-band; a press near the progress knob (40 px radius) is also accepted at the top. | Zune-specific horizontal/radial drag classification keeps radius-inward drags for navigation; `zune_near_knob` lets the knob escape the top-drawer exclusion. |
| 14 Braun 2.0 | Shared rim arc as a 40 px band plus 2 px padding (44 px); gain control remains a separate pill. | Art-left layout: pill scale slider with 44 px effective grab band (18 px grab/wander half-bands over the 14 px bar); circular layout: 44 px rim band (22 px grab, 40 px wander half-bands). | Left-edge back swipe (`x < 64`) remains excluded in circular layout; the shared recognizer otherwise captures outside-band drags after confirmation. |
| 15 Graphite | Visible centre pill slider 192 x 14 px with 15 px padding (44 px effective); the shared rim arc remains in the panel tree. | Pill slider 240 x 14 px; shared band gives 18 px vertical grab padding (50 px effective), with 24 px horizontal padding. | Shared ownership; the visible pill is non-clickable for seek so the shared recognizer handles press/move/release consistently. |

## Other interactive controls

- Quick Settings: shared brightness arc is 10 px wide with `ui_touch_min_arc`
  (44 px); Null's vertical slider is 6 x 160 px plus 19 px padding (44 px);
  Zune's arc is 4-5 px plus padding (44 px); Squash's arc is 7 px plus padding
  (45 px); Braun 2.0 uses a 44 px transparent hit band; Graphite's slider is
  192 x 14 px plus padding (44 px). The touch test walks the QS subtree and fails
  any clickable arc/slider below 44 px.
- Sliders and compact buttons generally use `lv_obj_set_ext_click_area` or
  `ui_touch_min_*` (for example EQ lines 22 px, colour picker slider 16 px,
  settings sliders 14-16 px, 42-46 px pills plus 4-16 px padding). Controls whose
  visible path is narrower keep the same visual and rely on the invisible pad.
- Home/Now Playing/QS/sheet overlays latch ownership at press time, so a drag
  that leaves the visual bounds still tracks and commits; explicit release and
  press-lost paths commit pending values and do not trigger navigation.

## Documented exceptions and boundaries

- **Packed keyboard keys**: keys remain at their theme's circular key pitch and
  use `ADV_HITTEST` plus a small 4 px pad; expanding them to overlapping 44 px
  squares would make neighbouring keys ambiguous. This is a deliberate edge
  exception; the visual key still provides a full comfortable target.
- **Rim strips and curved/sliver navigation controls**: edge swipe zones (top
  Quick Settings, side back/Apps, bottom Home) and curved list rows retain their
  theme geometry. Controls next to a rim keep hit bands bounded to the arc/line
  so a press outside the band (for example above the Disco seek line at y<40)
  stays available to the navigation gesture.
- **Round bezel**: decorative artwork and row backgrounds may reach the bezel;
  only interactive hit geometry is audited here. Screen clipping is covered by
  `docs/SCREEN_AUDIT.md` and `ui/tests/screen_audit_test.py`.
- **Lists**: a vertical drag beginning on a list row still scrolls the list;
  list-row hit heights follow the theme's row pitch and scroll contract, while
  fixed volume/seek/QS/EQ controls meet the 44 px target.

Real-Disc feel, drag accuracy and bezel interaction remain a separate device
verification step; host geometry passing does not replace it.
