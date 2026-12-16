# cjk-text-rendering Specification

## Purpose

Ensures that Japanese and Korean characters in user-supplied music metadata are drawn as real
glyphs throughout the interface, instead of placeholder boxes.

## Requirements

### Requirement: Japanese glyph coverage

The UI SHALL render every JIS X 0208 kanji, every hiragana and katakana character, and the
half-width katakana block (`U+FF61–U+FF9F`) as non-placeholder glyphs wherever user text is shown.

#### Scenario: Album title with a common kanji

- **WHEN** an album is titled `THE CORE - 核`
- **THEN** the album title shows 核 without a placeholder box

#### Scenario: Song title with reported kanji

- **WHEN** a song title contains 桜 or 涙
- **THEN** both characters render as glyphs in the song list

#### Scenario: Half-width katakana

- **WHEN** a track title contains half-width katakana such as `ｱｲｳ`
- **THEN** each half-width character renders without a placeholder

### Requirement: Korean glyph coverage

The UI SHALL render every precomposed modern Hangul syllable in `U+AC00–U+D7A3` as a
non-placeholder glyph in user text.

#### Scenario: Syllable outside KS X 1001

- **WHEN** a title contains a Hangul syllable outside the KS X 1001 set
- **THEN** the syllable renders as a glyph rather than a box

#### Scenario: Range boundary

- **WHEN** a title contains `가` (`U+AC00`) or `힣` (`U+D7A3`)
- **THEN** both render as glyphs

### Requirement: Theme-independent fallback

User-supplied text SHALL use the CJK-capable fallback chain in every theme, including Null and
Graphite, while retaining each theme's Latin typography.

#### Scenario: Non-Latin text in Null

- **WHEN** a Null-theme song list shows a Japanese or Korean title
- **THEN** the non-Latin characters render through the fallback chain

#### Scenario: Large primary size

- **WHEN** a 24 px or 28 px title contains a supported CJK character
- **THEN** the character renders visibly at that size without a placeholder

### Requirement: Coverage regression check

The project SHALL include an automated check that fails when a supported Japanese or Korean
character, including the reported strings, has no glyph in the fallback chain.

#### Scenario: Missing glyph is caught

- **WHEN** a supported character is removed from the generated font set
- **THEN** the coverage check fails and names the missing codepoint

#### Scenario: Reported strings stay covered

- **WHEN** the coverage check runs with `核`, 桜, 涙, `가` and `힣`
- **THEN** it confirms real descriptors and pixels for each
