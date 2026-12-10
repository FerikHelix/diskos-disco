# Tasks

## 1. Font generation

- [x] 1.1 Add a generator (extend `ui/tools/gen_intl_fonts.py` or add `ui/tools/gen_cjk_fonts.py`) that emits a JIS X 0208 + kana + half-width katakana font and a full modern Hangul font; verify the generated C files parse and contain the expected codepoint counts
- [x] 1.2 Generate `ui/font_cjk_jp_16.c` and replace `ui/font_kr_16.c`; verify a table check reports JIS X 0208, `U+FF61–U+FF9F` and all `U+AC00–U+D7A3` codepoints present
- [x] 1.3 Document the exact `lv_font_conv` version, Source Han input and licence in `ui/fonts/intl/README.md`; verify the documented command reproduces the committed C

## 2. Fallback chain

- [x] 2.1 Insert the new Japanese font after `lv_font_source_han_16_cjk` and keep `font_cjk_extra_16` before the Korean font in `ui/ui.c`; verify `ui_font_cjk()` reaches every link with a host build
- [ ] 2.2 Make `ui_font_user()` attach the CJK chain to the Null and Graphite theme fonts; verify a host render shows Japanese/Korean text in both themes while Latin keeps its theme face

## 3. Coverage tests

- [x] 3.1 Extend `ui/tests/font_coverage_test.py` with `核`, 桜, 涙, `THE CORE - 核`, half-width katakana, `가` and `힣`; verify the test passes on the new fonts
- [x] 3.2 Add a negative check that removes one glyph from a test copy and confirms the coverage check fails with its codepoint named

## 4. Size and build

- [ ] 4.1 Measure the compiled `mq_ui` size delta against the 3.7.2 payload; record it, and if it exceeds about 5 MB regenerate at 2 bpp or enable font compression and record the visual trade-off
- [ ] 4.2 Run `make -C ui CROSS= host-render` and `make -C ui check-theme`, then `python3 ui/tests/font_coverage_test.py`; verify all pass
- [ ] 4.3 Build the device binary with `ui/tools/build_device.py`; verify the ELF is static MIPS32r2/o32, FP64, NaN2008 and the helpers still build

## 5. Release and device verification

- [ ] 5.1 Rebuild `payload/mq_ui`, refresh `payload/mq_ui.build.json` and its `ui_source_sha256`, and add release notes; verify `python3 tools/check-release.py --tag v<version>` passes
- [ ] 5.2 Install the build through a signed SD update and confirm `THE CORE - 核`, the reported song titles, kana and Korean titles render in Library, Now Playing and lyrics on the real Disc; record the result

## Workflow follow-up

- Archive the change after the real-device result and the maintainer review are recorded.
- Add the two exact reported song titles to the regression list once supplied.
