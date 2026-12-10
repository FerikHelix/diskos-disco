# Spec Delta

## Purpose

Defines how the installer prepares a host, acquires official firmware, verifies it and flashes
diskOS onto the Snowsky Disc safely, on Linux, macOS and Windows.

## ADDED Requirements

### Requirement: Native Windows operation

On supported Windows 11 x64 hosts the installer SHALL run as a native application and SHALL NOT
require WSL, a private Linux distribution, usbipd-win or a separate Linux runtime.

#### Scenario: Fresh Windows host

- **WHEN** the user runs the Windows build on a PC that has never had WSL installed
- **THEN** the preflight completes without installing WSL or usbipd-win

#### Scenario: Device connected in mask-ROM mode

- **WHEN** the Disc is connected in mask-ROM mode with WinUSB available
- **THEN** the installer detects it and enables the install action

### Requirement: WinUSB setup

When the Disc's mask-ROM interface is present without a usable WinUSB binding, the installer SHALL
offer one explicit driver setup step, require administrator approval, and verify open, claim and
control access before any flash can start.

#### Scenario: Driver not bound

- **WHEN** the mask-ROM device appears with an unknown or missing driver
- **THEN** the installer offers USB driver setup and does not flash

#### Scenario: Setup succeeds

- **WHEN** the user approves WinUSB setup and the access check succeeds
- **THEN** the installer reports the Disc ready, with no flash started during setup

#### Scenario: Setup is refused

- **WHEN** the user cancels administrator approval
- **THEN** the installer reports that setup was cancelled and leaves the Disc untouched

### Requirement: Verified firmware acquisition

The installer SHALL obtain the selected official FiiO firmware from a pinned HTTPS catalogue,
verify its exact size and SHA-256, cache only verified bytes, and refuse to flash on any mismatch,
redirect to another host, timeout or cancellation.

#### Scenario: Default firmware download

- **WHEN** the user installs with the default V2.57 selection
- **THEN** the installer downloads the pinned V2.57 ZIP, verifies size and SHA-256, and uses it

#### Scenario: Corrupt or substituted download

- **WHEN** the downloaded bytes do not match the pinned size or hash
- **THEN** the installer deletes the partial file, reports the failure and starts no flash

#### Scenario: Offline or unavailable host

- **WHEN** the network is unavailable or the allowlisted host fails
- **THEN** the installer reports the failure and still accepts a matching local ZIP

### Requirement: Single-flow install

The Windows interface SHALL present one primary install action using detected defaults, and SHALL
keep firmware version, custom `mq_ui`, update keys and restore available without forcing the user
through separate setup tabs.

#### Scenario: Install with defaults

- **WHEN** the user opens the app with a supported Disc attached
- **THEN** the primary action installs the latest interface with V2.57 firmware defaults

#### Scenario: Advanced choices

- **WHEN** the user needs a different firmware version, own `mq_ui` or existing update keys
- **THEN** those choices are available from one Advanced area without leaving the install flow

### Requirement: Host parity

The Linux and macOS installation, update and restore paths SHALL keep their existing behavior and
error-code contract while the Windows path changes.

#### Scenario: Linux install

- **WHEN** a Linux user runs the existing installer command
- **THEN** the firmware selection, image build and flash behavior are unchanged

#### Scenario: Restore stock

- **WHEN** the user restores stock firmware on any supported host
- **THEN** the saved stock image or a matching local ZIP is validated before writing
