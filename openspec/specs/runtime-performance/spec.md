# runtime-performance Specification

## Purpose

Improves responsiveness and resource headroom of the diskOS UI on the X2000 software renderer without changing user-visible behavior.

## Requirements

### Requirement: Measured performance work
Performance changes SHALL target identified hot paths from profiling and record before/after measurements; documented claims MUST be separated from actual host and real-Disc results.

#### Scenario: Baseline and change measurement
- **WHEN** a hot path optimization is proposed
- **THEN** a baseline measurement and an after measurement are recorded for the same workload and environment

#### Scenario: Unverified claim prevention
- **WHEN** a result has only been measured on the host or in documentation
- **THEN** it is reported as host-only or unverified until confirmed on a Disc

### Requirement: Reduce avoidable runtime work
UI paths SHALL avoid redundant allocations, copies, layout passes, full-screen invalidations, and repeated decoding on startup, screen entry, list scrolling, artwork, database access, and theme rendering while preserving behavior.

#### Scenario: Scroll and list update
- **WHEN** a user scrolls a long library or moves through a themed list
- **THEN** rows update without decoding or allocating more than necessary for visible content

#### Scenario: Screen entry
- **WHEN** a screen is entered repeatedly
- **THEN** geometry/artwork/caches are reused where valid and unnecessary full-screen work is avoided

#### Scenario: Background/foreground interaction
- **WHEN** artwork or database work completes while the user interacts with the UI
- **THEN** foreground frames remain responsive and results are published without redundant redraws

### Requirement: Preserve correctness and platform contracts
Optimizations, compiler flags, or SIMD use MUST keep the target ABI/static linkage, theme identities, saved settings, audio behavior, fail-closed boot/update protections, and functional test results intact.

#### Scenario: Device build validation
- **WHEN** a candidate device build is produced
- **THEN** ELF/ABI/static-linkage checks pass and relevant host behavior tests still pass

#### Scenario: SIMD or compiler change rejected on regression
- **WHEN** an MSA/SIMD or compiler-flag change fails correctness checks or shows no measured benefit
- **THEN** it is not shipped and the build remains on the validated configuration

### Requirement: Device verification
Frame pacing, memory headroom, startup time, and interaction latency SHALL be validated on the physical Disc before a performance change is declared complete.

#### Scenario: Real-Disc performance check
- **WHEN** the candidate build is tested on a Disc
- **THEN** measured responsiveness and headroom meet the recorded target without functional regressions
