# screen-layout Specification

## Purpose

Keeps every screen readable, balanced, and clear of the round bezel across all themes, appearances, and metadata states.

## Requirements

### Requirement: Round-screen fit and safe area
Visible text, controls, and feedback SHALL stay within the visible 360×360 round area and clear of the bezel and theme navigation in both normal and mirrored layouts; critical labels and actions MUST NOT be clipped or hidden.

#### Scenario: Long metadata on each theme
- **WHEN** a screen displays a very long title, album, artist, or filename on any theme
- **THEN** the label fits, wraps, truncates with an ellipsis, or scrolls horizontally when selected, and never scrolls vertically

#### Scenario: Header and navigation near bezel
- **WHEN** a screen header, back button, or navigation control is near the round edge
- **THEN** it remains fully visible and operable without overlapping the status area or bezel

#### Scenario: Mirrored Disco layout
- **WHEN** Disco's left navigation or mirrored layout is selected
- **THEN** content and controls mirror without clipping or overlapping their opposite-side elements

### Requirement: Clear UI states
Loading, empty, disabled, missing-artwork, offline, and error states SHALL show readable, actionable text and MUST NOT rely on colour alone; missing values SHALL not leave broken or overlapping layout.

#### Scenario: Empty library or search
- **WHEN** a list has no items or a search returns no matches
- **THEN** the screen shows a clear message and next action within the safe area

#### Scenario: Missing artwork or long value
- **WHEN** artwork is missing or a value in a two-column layout would clip
- **THEN** a stable fallback layout is shown with the full actionable information accessible

### Requirement: Theme identity and setting compatibility
Layout fixes MUST preserve theme identities, saved setting IDs, option indices, per-theme preferences, and existing navigation workflows.

#### Scenario: Theme regression comparison
- **WHEN** layout changes are applied to a theme
- **THEN** its colours, typography, component styling, and intended density remain recognizably that theme

#### Scenario: Saved settings compatibility
- **WHEN** an existing user configuration is loaded after the changes
- **THEN** saved theme, layout, and display options map to the same choices without migration loss

### Requirement: Audit coverage and device confirmation
Host render coverage SHALL exercise every screen and theme in light/dark and palette variants, supported font sizes, mirrored layouts, long metadata, and empty/error states, and final layout clearance SHALL be confirmed on a real Disc.

#### Scenario: Host render matrix
- **WHEN** the render test matrix runs for audited screens and states
- **THEN** it detects clipping, overflow, overlap, or unreadable contrast regressions

#### Scenario: Real-Disc visual check
- **WHEN** the candidate build is reviewed on the physical round display
- **THEN** text, controls, and feedback clear the bezel across the key screens and themes
