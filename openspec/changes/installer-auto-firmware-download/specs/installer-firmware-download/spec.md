# Spec Delta

## Purpose

Allows the diskOS installer to automatically download, verify, and cache official FiiO firmware archives without asking the user to locate a ZIP file.

## ADDED Requirements

### Requirement: Automatic firmware acquisition
When the user has not supplied a local firmware path, the installer GUI and CLI SHALL automatically acquire the matching official FiiO firmware archive for a supported version, with progress reporting and cancellation, while retaining local-file input for offline use.

#### Scenario: GUI install without a chosen ZIP
- **WHEN** the user starts an install for a supported version without selecting a local firmware file
- **THEN** the installer automatically obtains the matching official archive or reports a clear actionable error

#### Scenario: CLI install without --firmware
- **WHEN** the user runs the install command without `--firmware` or `--stock`
- **THEN** the installer downloads and verifies the matching official firmware and continues the normal confirmation flow

#### Scenario: Local firmware still accepted
- **WHEN** the user supplies a local firmware ZIP or pre-extracted rootfs
- **THEN** the installer uses local input without requiring a network download

### Requirement: Integrity and secure transport
Firmware acquisition MUST use HTTPS with an allowlisted host policy, bounded redirects, pinned archive size and SHA-256 verification, and atomic cache publication; it MUST reject mismatches, short/oversized streams, insecure redirects, and unpinned versions.

#### Scenario: Redirect to disallowed host or scheme
- **WHEN** a firmware URL redirects to a host or scheme outside the allowlist
- **THEN** the download is refused with a coded error and no usable cache entry is published

#### Scenario: Hash or size mismatch
- **WHEN** downloaded bytes do not match the pinned size or SHA-256
- **THEN** the partial file is removed or rejected, the cache is not promoted, and the installer reports the mismatch

#### Scenario: Interrupted or cancelled download
- **WHEN** the user cancels or the connection drops
- **THEN** the download stops promptly, partial data is cleaned up, and retry restarts from byte zero

### Requirement: Verified cache and error reporting
The installer SHALL reuse a verified cached copy offline when available, SHALL expose typed errors with clear user actions for network/TLS/disk failures, and SHALL never redistribute FiiO firmware.

#### Scenario: Verified cache reuse
- **WHEN** a matching verified archive is already cached and the network is unavailable
- **THEN** the installer uses the cached archive without downloading

#### Scenario: Offline without cache
- **WHEN** no cache exists and the network is unavailable
- **THEN** the installer reports a coded download error with a retry or local-file option

### Requirement: Validation of acquisition and install path
Automated tests SHALL cover catalogue consistency, transport/redirect rules, size/hash checks, cancellation, cache reuse, and service/GUI/CLI wiring, and a real-Disc validation SHALL confirm an install built from an automatically downloaded official archive.

#### Scenario: Host firmware acquisition suite
- **WHEN** the firmware acquisition tests run with a fake transport and temporary cache
- **THEN** all success, rejection, cancellation, and cache cases pass

#### Scenario: Real-Disc install from downloaded firmware
- **WHEN** the candidate installer performs a full install on a supported Disc using an automatically downloaded archive
- **THEN** the firmware verifies, the image builds, and the install completes with the existing base-gate and fail-closed contracts intact
