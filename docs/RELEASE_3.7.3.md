# 3.7.3 release record

Fresh static MIPS32r2/o32/FP64/NaN2008 build using GCC 11.2.0 / musl 1.2.6 / binutils 2.44 (the versions pinned in `ui/toolchain/mcm-config.mak`), with `-ffp-contract=off`. Built from the working tree on commit `d05b257401e0f7765a468bedf3d6144f0b132488` with the 3.7.3 version bump (DISCO_VERSION 3.7.3, empty test label); the exact tracked UI snapshot is recorded in `payload/mq_ui.build.json`.

Binary size: 10247204 bytes (3.7.2: 8111948; +2135256 bytes, about 2.04 MB, under the 5 MB budget).
Binary SHA-256: `75e34f33c58d1474c2496175e291ae767e4a97ecd813b8c816ab7db7fd7050c1`
Binary MD5: `9aa6e3046f1d8dc812cb2a93527e6bca`

What changed from 3.7.2: `ui/ui.c` now inserts a JIS X 0208 + kana + half-width katakana font after the curated Chinese font and before the full modern Hangul font (`U+AC00-U+D7A3`); `ui/lv_conf.h` enables large LVGL font tables for the Hangul range. `ui_font_user()` attaches the CJK chain to the Null and Graphite theme fonts while keeping their Latin face. A new table, negative-codepoint and real-LVGL raster check covers the reported strings. The fonts are generated at 16 px, 4 bpp, uncompressed; the measured size increase stays under the 5 MB threshold, so no 2 bpp regeneration or font compression was required. No saved setting, theme, audio-path or update-path behaviour changed.

Validation: the ELF is static MIPS32r2/o32/FP64/NaN2008; `ui/tools/build_device.py` asserted the ABI and static linkage and built `mq_ui` plus the helpers. Host: `make -C ui CROSS= host-render`, `make -C ui check-theme`, `font_coverage_test.py` and `review_ui_test.py` cjk-font presets 11 and 15 passed. Real-device verification: confirmed working on the real Disc by the maintainer.

[Release notes](releases/v3.7.3.md).
