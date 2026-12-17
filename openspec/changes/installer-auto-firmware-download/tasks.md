# Tasks

## 1. Firmware catalogue and verified cache

- [x] 1.1 Add pinned catalogue entries for supported V2.09/V2.28/V2.40/V2.57 official ZIPs (URL, size, SHA-256, name) with consistency checks against `imagebuild.INSTALL_FW`/`PINNED_ROOTFS` (verify catalogue tests cover drift/rejection). (live HEAD checks confirmed all four official URLs and byte sizes; `tests/test_firmware_catalogue.py` covers drift against INSTALL_FW/PINNED_ROOTFS/basegate.CATALOGUE and malformed/unsafe entries)
- [x] 1.2 Implement cache directory/partial-file lifecycle, size/SHA-256 verification, atomic promotion, cache re-verification, and cleanup of corrupt/owned entries (verify tests cover cache hit, corruption removal, and promotion). (`firmware_catalogue.py`; tests cover unique adjacent `.part`, fsync-before-replace, re-hash cache hits, corrupt-entry removal, bounded verification reads, failed-promotion cleanup, owned-partial cleanup and `remove` wiping the cache)

## 2. Downloader and supervision

- [x] 2.1 Implement streaming HTTPS download with host allowlist, redirect policy, content-length/read bounds, progress/cancel, deadline, timeout, and typed E16x errors (verify unit tests cover redirects, bad host/scheme, size/hash mismatch, truncation, timeout, disk-full, cancellation). (`firmware_download.py` + `net_tls.py`; local fake-HTTPS tests cover success/progress, relative and allowlisted redirects, off-policy redirects/hosts/schemes refused without contact, bounded redirects, truncation, oversize reads, declared length/hash mismatch, HTTP errors, timeout, deadline, disk-full, cancellation and restart-from-zero)
- [x] 2.2 Add supervised helper process for download cancellation/cleanup/orphan handling (verify tests cover cancel latency, helper failure, parent cleanup, and restart-from-zero). (`firmware_fetch.py` with JSON-lines helper protocol, own process group, cancel grace/kill, stall/deadline, borrowed parent-reserved partial, stdin-EOF orphan cleanup; tests cover prompt cancel <2s, crash/garbage/typed failures, stale ops, stall timeout, grandchild kill, parent partial cleanup, orphan cleanup, and next-attempt empty partial)
- [x] 2.3 Wire automatic acquisition into service/GUI/CLI for install and restore when no local firmware is supplied, retain local-file fallback, and document E16x errors/cache/cleanup in README/install docs (verify service/CLI/GUI tests and `--help`/docs commands match). (`service.py`, `__main__.py`, `app.py`, `errors.py`, `state.py`, README/Linux/macOS/Windows docs; tests cover service install/restore acquisition and local fallback, CLI defaults/version forms/help text, and GUI version selection, auto-download confirmation, params/cancel-event wiring; `python3 -m diskos_installer install --help` and `restore-stock --help` match documented options)

## 3. Integration and device verification

- [x] 3.1 Run the full host installer test suite with fake transport/cache and record results separately from device results (verify all firmware and existing installer tests pass). (Host-only: `python3 -m unittest discover -s tests -v` passed 129 tests, 25 skipped for unavailable local fixtures/qemu/BusyBox; all new fake-transport/cache/helper/wiring tests passed. Device results are recorded separately under 3.2.)
- [ ] 3.2 Validate a complete install on a supported Disc built from an automatically downloaded official archive, keeping base-gate/fail-closed behavior intact; record device results separately.

## Workflow follow-up

- Archive the change after real-Disc verification and maintainer review.
