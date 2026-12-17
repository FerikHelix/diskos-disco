# Design rules

Themes differ on purpose: there's no universal ring angle, font, accent, card radius or Music layout.

- Design at 360×360 with the round bezel visible.
- Keep text, controls and feedback clear of the bezel and theme navigation; check Disco's mirrored side.
- Use colour roles (`TC`) and font roles (`TF`); keep international fallback chains. Respect explicit component
  styling and `kit_keep` exceptions.
- Target ≥44×44 px effective touch areas; measure hit areas, not visuals. (Not all existing controls meet this.)
- Labels never scroll vertically: fit, wrap, truncate or scroll horizontally when selected. Lists and lyrics scroll by design.
- Preserve theme identity: artwork and translucency (Disco), pixel type and palettes (Null), bold rounded forms
  (Squash), typography and accent (Zune), and the existing Ring, Braun and Stone designs.
- Keep saved IDs, option indices and per-theme prefs stable. The "Ring" layout option is not the Ring theme.
- Keep animations and responsiveness. Optimise by reusing geometry and artwork, not by cutting animations.
- Loading, empty, disabled and error states need readable, actionable text; never rely on colour alone.
- Test light, dark and palette variants with long metadata and missing artwork. Host renders don't prove device
  performance or hardware safety.

Implementation: [theme contract](../themes.md), `ui/theme.c`, `ui/theme_kit.c`, `ui/curvelist.c`, theme modules.
Settings: [reference](DISPLAY_SETTINGS.md).

## Screen audit exceptions

`docs/SCREEN_AUDIT.md` records the host audit matrix and its intentional exceptions. Rows inside a
masked vertical scroll-list viewport may pass behind the bezel while scrolling; headers, back/navigation
controls, fixed buttons, popups and feedback labels must remain fully inside the round safe area.
Decorative artwork/backgrounds may reach the circle edge. Theme-specific curvature and density stay
unless they hide or clip a critical control. Use `ui/tests/screen_audit_test.py` as the host gate and
confirm final bezel/contrast clearance on a real Disc.

## Touch target exceptions

`ui/touch.h` / `ui/touch.c` define the shared effective hit geometry. Interactive controls target at
least 44x44 px including invisible ext-click padding; narrow theme-native visuals stay unchanged. See
`docs/TOUCH_AUDIT.md` for the per-theme inventory and documented exceptions (for example, tightly packed
keyboard keys and rim strips that depend on non-overlapping edge swipe zones).
