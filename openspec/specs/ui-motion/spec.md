# ui-motion Specification

## Purpose

Provides coherent, interrupt-safe, software-renderer-friendly motion across transitions and theme animations.

## Requirements

### Requirement: Coherent motion language
Screen transitions, popups, toasts, volume/shade panels, and theme animations SHALL use shared motion tokens and easing rules with documented, intentional theme-specific overrides, producing consistent start and end behaviour without flicker or seams.

#### Scenario: Push and pop navigation
- **WHEN** the user opens and closes a screen
- **THEN** the transition uses the current theme's expected direction, timing, and easing and settles in the exact rest state

#### Scenario: Popup, volume, and shade motion
- **WHEN** a popup, volume overlay, or Shade opens or closes
- **THEN** it animates smoothly from its current state and leaves no stale overlay, border, or opacity behind

### Requirement: Interrupt-safe transitions
Interrupted or rapidly repeated animations SHALL cancel prior callbacks, normalize hidden and visible screen states, and MUST NOT hide the new screen, leave a stray screen on top, or leave input stuck.

#### Scenario: Rapid back and forward
- **WHEN** navigation is interrupted by another push or pop before the previous animation finishes
- **THEN** the final screen is shown at rest with correct opacity, position, scale, and visibility

#### Scenario: Leaving a screen mid-transition
- **WHEN** a user leaves a screen or an animation such as Immersive/Shade closes while another animation is in flight
- **THEN** stale completion callbacks do not alter the newly active screen and input is not captured by the old view

### Requirement: Performance-aware motion
Animations SHALL avoid unnecessary full-screen redraws and stay responsive within the software renderer's frame budget; optimization MUST NOT remove required feedback or theme identity solely to improve benchmark numbers.

#### Scenario: Animation on a heavy screen
- **WHEN** a transition runs over a screen with artwork, lists, or dynamic content
- **THEN** only the necessary layers redraw and slow-frame diagnostics record no unacceptable stalls

#### Scenario: Animation budget exceeded
- **WHEN** too many value animations are requested at once
- **THEN** the system applies its bounded concurrency policy and still reaches a coherent end state

### Requirement: Motion verification
Host tests SHALL cover transition cancellation, rest-state normalization, and callback safety, and real-Disc validation SHALL confirm visual smoothness and input responsiveness.

#### Scenario: Host animation suite
- **WHEN** host tests start, interrupt, and complete transitions and popup animations
- **THEN** the expected final screen state and widget visibility are observed with no stale callbacks

#### Scenario: Real-Disc motion check
- **WHEN** the candidate build is navigated on a Disc across themes and heavy screens
- **THEN** transitions feel smooth and responsive without visible flicker, tearing, or input lag
