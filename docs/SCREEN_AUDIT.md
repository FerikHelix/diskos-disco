# Screen audit notes

`ui/tests/screen_audit_test.py` runs the production host renderer over the
round-screen audit matrix: themes 6 and 8-15, dark/light variants, small/default/
large layout font sizes, mirrored Disco (`DISCO_SIDE=1`), long Latin metadata,
CJK fallback text, missing artwork, empty/long/disabled queues, empty Stats,
Weather loading/unavailable/long-location states, Bluetooth off/scanning states
and both search entry paths.

The renderer emits `ROUND_VIOLATION` for visible labels and painted buttons whose
clipped rectangle leaves the 360 px circle (radius 180 around 180,180), and
`VERTICAL` for labels configured to scroll vertically or whose line box is
shorter than the font line height. `ASSERT_NO_VERTICAL=1` makes vertical-scroll
regressions fail the run.

## Fixed in this change

- Headers/titles and back controls: Disco/Null/Squash Working mode titles raised
  clear of the top bezel arc; Null Song Info header uses the compact header face
  and an inset back key; Braun 2.0 header width narrowed to stay inside the arc;
  Null radio/index status and path/format value rows reflow inside the circle.
- Round-safe layouts: Ring bottom control row, search magnifier/query/caret,
  Zune location/weather box, Zune modes title, Zune QS banner/content, Zune
  music time face, Disco/Zune EQ/Braun fader and preset-pill insets, BT/Wi-Fi
  list viewport sizes, curved-list row labels shrink with narrowed rows, and
  Zune dial rows crossing the safe circle are hidden.
- Text fitting: long labels fit, wrap, truncate or scroll horizontally; list row
  labels have at least their font line height (for example Braun Queue artist
  rows and Squash one-line settings rows), so LVGL never starts vertical label
  scrolling.
- States: theme-specific empty/disabled/loading/error labels were checked and
  rendered through the state scenes above (Queue disabled controls, Stats empty
  state, Weather fetching/unavailable, Bluetooth off/scanning, missing artwork,
  and Zune/Squash empty shortcut states).

## Intentional exceptions (masked scroll-list rows)

Rows inside a vertically scrolling list are allowed to pass behind the round
bezel while scrolling. The physical display mask clips them; their list
viewport keeps the first/last row reachable with bottom padding and the theme's
fade strip. The audit reports these as `ROUND_MASKED` rather than a failure.
This is limited to descendants of a vertical scrollable viewport whose overflow
is clipped; headers, back/navigation controls, fixed buttons, popups and
status/feedback labels are still checked strictly as `ROUND_VIOLATION`.

Intentional visual exceptions (not masked lists):

- Zune/Braun curved or scrolling lists and Disco's navigation sliver keep their
  theme-specific row curvature; content is clipped by the bezel rather than
  reshaped into rectangular cards.
- Decorative artwork/rendered backgrounds may extend to the circle edge; only
  interactive/labelled elements are audited.
