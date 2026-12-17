# battery-life Specification

## Purpose

Reduces unnecessary CPU, display, and background activity to improve battery life while preserving required device behaviour and wake responsiveness.

## Requirements

### Requirement: Reduce unnecessary wakeups and redraws
When the screen is off, dimmed, showing a static saver, or otherwise idle, timers, animations, pollers, and redraws that cannot affect visible output or required background state SHALL pause, defer, or batch; hidden game/app timers MUST stop.

#### Scenario: Screen fully off
- **WHEN** the display is off during normal standby or playback
- **THEN** nonessential timers and animations stop or slow to the documented idle cadence and required keep-alives remain active

#### Scenario: Static screen while lit
- **WHEN** the current screen is unchanged and no animation or input is active
- **THEN** the UI does not perform unnecessary redraws or high-frequency polling

#### Scenario: Leave a game or animated screen
- **WHEN** the user leaves a game or animated screen
- **THEN** its frame timer stops and no background frames are produced for it

### Requirement: Preserve safety and required background behaviour
Power optimizations MUST preserve deliberate player/status keep-alives, SD/storage guards, lock/wake behaviour, idle power-off, connectivity/audio features, and signed-update protections.

#### Scenario: Playback with screen off
- **WHEN** music plays while the screen is off
- **THEN** the device remains responsive to wake/lock/keys and does not hit the documented device idle-freeze condition

#### Scenario: SD card work and shutdown
- **WHEN** storage handoff, SD writes, or idle shutdown are active
- **THEN** power saving does not bypass quiesce, drain, or sync safeguards

#### Scenario: Network or background feature
- **WHEN** Bluetooth, Wi-Fi, weather, lyrics, or library work is active
- **THEN** required updates still complete or resume correctly and failures remain visible on wake

### Requirement: Measured battery and wakeup diagnostics
Battery/current impact SHALL be evaluated with on-device measurements and host wakeup/redraw diagnostics; no battery improvement SHALL be claimed from documentation or host-only tests.

#### Scenario: Host idle diagnostics
- **WHEN** host diagnostics run through idle, dimmed, and off-state transitions
- **THEN** wakeup/redraw counts and active timers are reported for review

#### Scenario: Real-Disc battery comparison
- **WHEN** the candidate build is compared with the baseline on a Disc
- **THEN** measured drain/current and wake latency are recorded, and any regression in responsiveness or required behaviour blocks release
