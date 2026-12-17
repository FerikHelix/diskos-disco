# games/space-invaders Specification

## Purpose

Defines the built-in fixed-shooter game: launch, touch controls, waves, scoring and pause behavior
on the Disc.

## Requirements

### Requirement: Launch and exit

The game SHALL be listed in All apps, open through a landing page, and return to the previous
interface when the player exits.

#### Scenario: Launch from All apps

- **WHEN** the user selects Space Invaders in All apps and taps Play
- **THEN** the game starts and owns the screen until it is exited

#### Scenario: Exit

- **WHEN** the player uses the game's exit control or the system app-exit gesture
- **THEN** the previous screen returns and no game timer keeps running

### Requirement: Touch controls

A horizontal drag SHALL move the cannon, and a tap SHALL fire one player bullet, with drags not
triggering a shot and a fire rate limited so holding does not flood the screen.

#### Scenario: Move and fire

- **WHEN** the player drags left or right and then taps
- **THEN** the cannon moves with the drag and one bullet is fired

#### Scenario: Drag does not fire

- **WHEN** the player drags to reposition without tapping
- **THEN** no player bullet is fired

### Requirement: Wave and combat rules

Aliens SHALL move as a formation, descend when they reach an edge, and advance a wave when the
formation is cleared; player bullets SHALL destroy aliens, enemy fire SHALL cost a life, and losing
all lives SHALL end the run.

#### Scenario: Destroying an alien

- **WHEN** a player bullet overlaps an alien
- **THEN** the alien is removed and the score increases

#### Scenario: Formation reaches the edge

- **WHEN** the formation reaches the left or right boundary
- **THEN** it reverses direction and descends one step

#### Scenario: Wave cleared

- **WHEN** the last alien in a formation is destroyed
- **THEN** the next wave starts with a faster formation

#### Scenario: Last life lost

- **WHEN** the player loses the final life
- **THEN** the run ends and the game-over state shows the score and best score

### Requirement: Best score persistence

The game SHALL keep the best score across restarts and signed updates, and SHALL treat a missing or
corrupt score file as zero without crashing.

#### Scenario: Restart

- **WHEN** the player restarts the Disc after setting a best score
- **THEN** the best score is still shown

#### Scenario: Corrupt score file

- **WHEN** the score file is unreadable or malformed
- **THEN** the game starts with a best score of zero and rewrites a valid file

### Requirement: Screen, theme and playback

The game SHALL render inside the 360x360 round safe area with theme colour roles, pause when the
screen turns off or the app loses focus, and never control stock playback.

#### Scenario: Screen off during a wave

- **WHEN** the screen turns off or the device enters standby during play
- **THEN** the game pauses and does not advance until the screen returns

#### Scenario: Music playing

- **WHEN** music is playing and the game is opened
- **THEN** playback continues unchanged while the game runs

### Requirement: Responsive frame pacing

The game SHALL keep a bounded object budget and remain playable on the Disc without dropping input
responsiveness as the formation grows or bullets accumulate.

#### Scenario: Full formation

- **WHEN** a full formation, shields and both bullet pools are active
- **THEN** touch movement and firing stay responsive in a real-device run

#### Scenario: Repeated waves

- **WHEN** several waves are cleared in one session
- **THEN** object and memory use stay bounded
