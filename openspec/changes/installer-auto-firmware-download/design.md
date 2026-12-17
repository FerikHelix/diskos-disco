# Design

## Context

`diskos_installer` currently requires `--firmware`/`--stock` in the CLI and a file picker in `app.py`. `imagebuild.py` already validates extracted rootfs hashes and supports V2.09/V2.28/V2.40/V2.57 (`INSTALL_FW`/`PINNED_ROOTFS`), but there are no whole-ZIP pins or downloader. The upstream diskOS repository demonstrates the desired user flow and security invariants (pinned catalogue, verified cache, streaming download, typed errors). This project's installer is MIT; the reference implementation is GPL-3.0-or-later, so implementation should follow the documented behaviour without copying GPL code verbatim.

## Goals / Non-Goals

**Goals:**
- Automatic, verified, cancellable acquisition in GUI and CLI with offline local-file fallback.
- No unverified bytes ever reach image extraction; no firmware redistribution.

**Non-Goals:**
- Changing rootfs/image validation, preflight, base gate, or flashing; Windows packaging changes.

## Decisions

- **Pinned catalogue module** for the four supported versions with official URL, exact byte size, SHA-256, and display name. Populate from authentic official archives and add consistency tests linking catalogue versions to `imagebuild.INSTALL_FW`/`PINNED_ROOTFS`.
- **Stdlib streaming downloader** (HTTPS, host allowlist, max redirects, no HTTP fallback, Content-Length check, bounded reads, exact size/SHA-256) writing to a cache-owned `.part` in the installer state directory and atomically promoting after rehash. Cache entries are re-verified on every reuse. Interrupted/failed downloads restart from byte zero and leave no usable entry.
- **Supervised helper process** for network waits/cancellation (parent reserves partial path, polls cancel/heartbeats/deadlines, cleans up on failure/orphan) so GUI/CLI cancellation is prompt without trusting threads. If a helper is impractical in the existing frozen build, fall back to a bounded thread design only if cancellation/timeout guarantees remain testable.
- **Service/GUI/CLI wiring**: resolve firmware before `service.do_install`/restore; add `diskos_installer` firmware resolver that chooses explicit local file, verified cache, or download; CLI `install` without `--firmware`/`--stock` auto-downloads the selected/default V2.57; GUI shows source/progress/cancel and keeps Browse. Add E16x error codes (`E160`–`E170`) with actions and README error table entries. Extend `remove` cleanup for owned cache/partials if applicable without touching user-selected originals.
- **Tests**: fake HTTP/TLS transport + temporary state dir for success, redirects, host/scheme refusal, size/hash mismatch, truncation, cancellation, cache reuse/corruption, disk full, service/CLI/GUI wiring.

## Risks / Trade-offs

- [Official URL/checksum drift or TLS/proxy failures] → pinned mismatch refuses with actionable error and local-file fallback; tests pin every catalogue entry; document proxy/cert behaviour.
- [Large ZIP download (~100–130 MB) fills disk/hangs] → check free space, stream bounded chunks, deadline/heartbeat, atomic cleanup.
- [Helper process lifecycle bugs] → supervised test seams for cancel/orphan/deadline; kill only own group.
- [Licence contamination from reference code] → implement fresh based on specs; review any dependency/licence additions; keep notices accurate.

## Migration Plan

Existing local `--firmware`/GUI selection keeps working. New cache lives under the installer state folder; clearing it only removes owned downloads. Rollback removes new modules/wiring and restores file-picker-required behavior.

## Open Questions

None affecting the spec; exact cache retention/policy can follow existing `state.py` conventions during implementation.
