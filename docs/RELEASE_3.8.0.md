# 3.8.0 release record

Fresh static MIPS32r2/o32/FP64/NaN2008 build using GCC 11.2.0 / musl 1.2.6 / binutils 2.44 (the versions pinned in `ui/toolchain/mcm-config.mak`), with `-ffp-contract=off`. Built from the working tree on commit `e22579e8da8b579d18a75972fd3fa45d8f219f7c` with the 3.8.0 version bump (DISCO_VERSION 3.8.0, empty test label); the exact tracked UI snapshot is recorded in `payload/mq_ui.build.json`.

Binary size: 10275352 bytes
Binary SHA-256: `3405aaa2d4cb8caf28f7b23a792b057c8005230ff5d8cd925c7fe028ff9ef54f`
Binary MD5: `727cbf2f38ea8e263b3948cde25159f1`

What changed from 3.7.3: built-in Flappy Bird and Space Invaders; 360x360 layout audit fixes; shared 44 px
effective touch targets and drag handling; generation-safe motion tokens and transitions; runtime performance
improvements (cached radio probes, Quick Settings reuse, combined `art-sharp` decode, fewer Null drag style
writes); visibility-gated background timers; native Windows installer and verified automatic firmware download
work. MSA compilation was evaluated and left disabled.

Validation: the ELF is static MIPS32r2/o32/FP64/NaN2008; `ui/tools/build_device.py` asserted the ABI and static linkage and built `mq_ui` plus the helpers. Host: `make -C ui CROSS= host-render`, `make -C ui check-theme`, `make -C ui/tests run`, `artdec_test.py`, `art_responsiveness_test.py`, `history_test.py`, `queue_test.py`, `review_ui_test.py`, `screen_audit_test.py` and focused host render runs passed; known pre-existing baseline mismatches remain recorded in the archived change notes. Real Disc: runtime-performance candidate accepted as faster and good; battery drain measurement and final wide device reviews for games, touch, motion, layout and native Windows/automatic firmware remain pending. `ui/prof.c` compiles for MIPS with `-DDISKOS_PROFILE`.

[Release notes](releases/v3.8.0.md).
