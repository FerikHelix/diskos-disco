# touch-controls Specification

## Purpose

Makes touch and drag interactions reliable on the Disc's round capacitive screen across every theme without changing visual designs.

## Requirements

### Requirement: Minimum effective touch areas
Every interactive control SHALL expose an effective touch area of at least 44×44 px, measured at hit-test time, including volume overlays, seek line/arc, sliders, rim controls, and small buttons; any exception MUST be documented with its reason and remain comfortably tappable.

#### Scenario: Thin visual seek line
- **WHEN** the user presses slightly above or below the visible Music progress line
- **THEN** the press still lands on the seek control and does not leak to another action

#### Scenario: Volume overlay drag starts beside the arc
- **WHEN** the user touches within the expanded hit band of the volume arc or slider in any theme
- **THEN** the volume control receives the gesture and tracks the finger

#### Scenario: Small button near the bezel
- **WHEN** the user taps a compact control using its expanded invisible hit area
- **THEN** the control activates without triggering a neighbouring control

### Requirement: Consistent drag capture and release
Drag interactions on volume, seek line/arc, and sliders SHALL start on press, continue tracking while the finger moves outside the visual bounds, commit the value on release and press-lost, and must not be stolen by navigation or back/Apps swipes.

#### Scenario: Finger slides off the seek line
- **WHEN** a drag begins on the Music seek line and moves vertically away from it
- **THEN** scrubbing continues until release, the final seek is committed, and no screen swipe occurs

#### Scenario: Volume arc released outside the arc
- **WHEN** a volume drag ends after the finger leaves the visible arc
- **THEN** the pending value is committed and the overlay follows its normal hide/tap behaviour

#### Scenario: Mirrored Disco layout
- **WHEN** Disco navigation is mirrored to the left side
- **THEN** expanded hit regions and drag ownership mirror with the layout and keep the same behaviour

### Requirement: Gesture compatibility
Expanded touch regions MUST NOT block required navigation, Quick Settings pull-down, back/Home swipes, list scrolling, or theme-specific gesture zones; overlapping regions SHALL resolve deterministically with the foreground control winning over background gesture zones.

#### Scenario: Swipe from screen edge
- **WHEN** the user starts a back or Home swipe from an edge outside an active control hit region
- **THEN** the navigation gesture works as before

#### Scenario: Scroll a list under touch targets
- **WHEN** the user drags vertically over a list row or compact control in a scrolling list
- **THEN** scrolling still works according to the screen's touch contract

### Requirement: Touch verification
Host hit-test/event tests SHALL cover representative theme controls and conflict cases, and real-Disc testing SHALL validate touch feel, drag accuracy, and edge/bezel interactions across themes and mirrored layouts.

#### Scenario: Host hit-test suite
- **WHEN** host tests probe press, drag-outside, release, press-lost, and competing gesture zones for each control pattern
- **THEN** the intended control owns the gesture and commits the expected value

#### Scenario: Real-Disc touch check
- **WHEN** the candidate build is tested on a Disc across volume, seek, and slider variants in every theme
- **THEN** each control is comfortably usable and does not interfere with navigation
