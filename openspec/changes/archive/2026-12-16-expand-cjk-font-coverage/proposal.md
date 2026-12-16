# Proposal

## Why

Real Disc libraries contain Japanese and Korean titles, but the shipped CJK fallback is a small
curated subset: about 1,500 kanji and the 2,350 KS X 1001 Hangul syllables. Common characters such
as 核 (`U+6838`), 桜 (`U+685C`) and 涙 (`U+6DDA`) render as tofu, and many modern Korean names do
the same. The existing coverage test only checks a Chinese sample, so the gap stays invisible.

## What Changes

- Expand the Japanese fallback to JIS X 0208 kanji plus hiragana, katakana and half-width katakana.
- Expand the Korean fallback to all precomposed modern Hangul syllables (`U+AC00–U+D7A3`).
- Keep the 16 px CJK fallback approach, but make every theme's user-text font use the chain (Null
  and Graphite currently return a theme font with no fallback).
- Add automated coverage tests for Japanese, Korean and the reported strings.
- Record the resulting `mq_ui` size change and refresh the payload source hash as part of the
  normal release build; no saved setting, theme choice or audio behavior changes.

## Capabilities

### New Capabilities

- `cjk-text-rendering`: guarantees that supported Japanese and Korean characters appear as real
  glyphs in user-supplied track, album, artist, folder and lyric text.

### Modified Capabilities

- None.

## Impact

- `ui/ui.c` fallback chain and `ui_font_user()`.
- `ui/font_cjk_extra_16.c`, `ui/font_kr_16.c`, the vendored Source Han font and their generators.
- `ui/tools/gen_intl_fonts.py` / a new CJK generator, and `ui/fonts/` inputs.
- `ui/tests/font_coverage_test.py`, `ui/Makefile`, and release metadata under `payload/`.
- `mq_ui` binary size and `ui/` source hash; every `ui/` edit forces a fresh payload for release.
