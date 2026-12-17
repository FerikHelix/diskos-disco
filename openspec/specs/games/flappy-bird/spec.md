# games/flappy-bird Specification

## Purpose

Defines the built-in tap-to-flap game: how it is launched, played, scored and paused on the Disc.

## Requirements

### Requirement: Launch and exit

The game SHALL be listed in All apps, open through a landing page, and return to the previous
interface when the player exits.

#### Scenario: Launch from All apps

- **WHEN** the user selects Flappy Bird in All apps and taps Play
- **THEN** the game starts and owns the screen until it is exited

#### Scenario: Exit

- **WHEN** the player uses the game's exit control or the system app-exit gesture
- **THEN** the previous screen returns with no game state left running

### Requirement: Controls and run rules

A tap SHALL flap the bird upward, gravity SHALL pull it down, passing a pipe pair SHALL increase
the score, and touching a pipe, the ground or the top boundary SHALL end the run.

#### Scenario: Passing a pipe

- **WHEN** the bird clears a pipe pair without contact
- **THEN** the score increases by one

#### Scenario: Collision

- **WHEN** the bird touches a pipe, the ground or the ceiling
- **THEN** the run ends and the game-over state shows the score and best score

#### Scenario: Increasing difficulty

- **WHEN** the score rises
- **THEN** the pipe spacing or speed increases within a playable limit

### Requirement: Best score persistence

The game SHALL keep the best score across restarts and signed updates, and SHALL treat a missing or
corrupt score file as zero without crashing.

#### Scenario: Restart

- **WHEN** the player restarts the Disc after setting a best score
- **THEN** the best score is still shown

#### Scenario: Corrupt score file

- **WHEN** the score file is unreadable or malformed
- **THEN** the game starts with a best score of zero and rewrites a valid file

### Requirement: Screen and theme behavior

The game SHALL render inside the 360x360 round safe area, use theme colour roles, remain readable
in light and dark variants, and pause when the screen turns off.

#### Scenario: Screen off during a run

- **WHEN** the screen turns off or the device enters standby during a run
- **THEN** the game pauses and does not advance physics until the screen returns

#### Scenario: Theme variant

- **WHEN** the theme or light/dark variant changes
- **THEN** the game keeps contrast and does not draw outside the bezel

### Requirement: Playback coexistence

The game SHALL NOT start, stop or reconfigure stock playback, and SHALL remain silent.

#### Scenario: Music playing

- **WHEN** music is playing and the game is opened
- **THEN** playback continues unchanged while the game runs
