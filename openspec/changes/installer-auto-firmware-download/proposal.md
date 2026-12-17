# Proposal

## Why

The installer currently asks users to find and choose FiiO's firmware ZIP before it can build a diskOS image. That is a common point of confusion and failure. The upstream diskOS installer already offers a verified firmware download, so this project should fetch the correct official archive automatically while keeping local-file use for offline cases.

## What Changes

- Add a pinned firmware catalogue for the supported V2.09, V2.28, V2.40, and V2.57 official FiiO ZIPs with exact size and SHA-256 verification.
- Add a streaming downloader and verified cache: HTTPS only with allowed hosts, bounded redirects, timeout/cancel, progress events, capped reads, atomic `.part` promotion, and restart-from-zero on failure.
- Make the GUI and CLI acquire the matching firmware automatically when no local `--firmware` path is supplied; reuse a verified cached copy and keep the local-file fallback.
- Add coded errors (E16x family), clear user messages, and documentation for offline/network/proxy failures; never redistribute FiiO firmware.
- Add tests for catalogue consistency, host/TLS/redirect rejection, size/hash mismatch, cancellation, cache reuse, and service/CLI/GUI wiring.
- **Out of scope:** changing image-build/base-gate validation, accepting unpinned or modified firmware, redistributing firmware, and native Windows packaging (tracked separately).
- **Requires real-Disc verification:** a complete install built from an automatically downloaded official ZIP on a supported Disc.

## Capabilities

### New Capabilities
- `installer-firmware-download`: Verified automatic acquisition and caching of official FiiO firmware archives.

### Modified Capabilities

## Impact

Adds `diskos_installer/firmware_catalogue.py`, `firmware_download.py`, and `firmware_fetch.py`; updates `service.py`, `app.py`, `__main__.py`, `errors.py`, `requirements.txt` if TLS roots are added, README/Linux/macOS/Windows install docs, and installer tests.
