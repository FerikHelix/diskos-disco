# Extra scripts for user text

Prepared subsets used by `ui/tools/gen_intl_fonts.py` (see that script for how they are made):

- `NotoSansThai-Disco.ttf` - Noto Sans Thai, Thai block, tone marks moved above the upper vowels.
- `NotoSans-Vietnamese.ttf` - Noto Sans, precomposed Vietnamese letters (U+1EA0-U+1EF9).
- `NotoSansKR-KSX1001.otf` - historical KS X 1001 subset; no longer used. Korean is now generated
  from the full Noto Sans CJK KR by `ui/tools/gen_cjk_fonts.py`.

All SIL Open Font License 1.1: Noto Sans and Noto Sans Thai `licenses/OFL-1.1-NotoSans.txt`; Noto Sans CJK is Source
Han Sans, `licenses/OFL-1.1-SourceHanSans.txt`.

## Japanese and Korean fallbacks

`ui/font_cjk_jp_16.c` and `ui/font_kr_16.c` are generated from the full Noto Sans CJK JP/KR
regular OTFs, which are not committed (about 16 MB each):

- https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/Japanese/NotoSansCJKjp-Regular.otf
  - 16,467,736 bytes, SHA-256 `68a3fc98800b2a27b371f2fb79991daf3633bd89309d4ffaa6946fd587f375b5`
- https://github.com/notofonts/noto-cjk/raw/main/Sans/OTF/Korean/NotoSansCJKkr-Regular.otf
  - 16,433,112 bytes, SHA-256 `6bcb2a0703aa137e874fc2dffa85f6c21ba9a67fa329e81b8c801663af7e992a`

The generator needs Node and `lv_font_conv` 1.5.3:

```sh
npm install --prefix /tmp/fontgen lv_font_conv@1.5.3
python3 ui/tools/gen_cjk_fonts.py \
  --jp-font /tmp/fontgen/NotoSansCJKjp-Regular.otf \
  --kr-font /tmp/fontgen/NotoSansCJKkr-Regular.otf \
  --converter /tmp/fontgen/node_modules/lv_font_conv
python3 ui/tools/gen_cjk_fonts.py --check
```

The Japanese font covers JIS X 0208 ideographs and kana, plus the half-width katakana block
`U+FF61-FF9F`. The Korean font covers every precomposed modern Hangul syllable `U+AC00-U+D7A3`.
JIS X 0208 also contains a few punctuation and symbol codepoints that Noto Sans CJK JP omits
(for example `U+2252`); they are outside the user-text guarantee and are not part of `--check`.
