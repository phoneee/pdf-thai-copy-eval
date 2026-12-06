# How each producer maps glyphs to text (source reading)

Question: when one glyph must stand for different text in different places (Thai SARA AM
U+0E33 shapes to NIKHAHIT + the same SARA AA glyph used for U+0E32), what goes into
ToUnicode, and does the producer duplicate glyphs or use Type3 to get a unique code?

Summary: none of the producers below gives a glyph a second code or wraps it in Type3 to
carry different text. Each keeps one ToUnicode entry per glyph and falls back to
`/ActualText`. `analyze.py` agrees on the PDFs in this repo: 0 glyphs emitted under more
than one code for every producer except the phoneee/krilla fork.

Pinned revisions: LibreOffice `40a48f56` (master) and `9dea406a` (26.8.2.2), texlive-source
`4387e30b`, luaotfload `f0d45e3d`, Skia `a6c6ea6d`, cairo `07adef44`, HarfBuzz `9644ff2a`.

## LibreOffice

- One-byte subsets of up to 255 codes per font, keyed by glyph id: a glyph keeps one code
  and the text it was first registered with
  ([pdfwriter_impl.cxx#L5926-L5970](https://github.com/LibreOffice/core/blob/40a48f569f9461343861b45fb5696a63c60af048/vcl/source/pdf/pdfwriter_impl.cxx#L5926-L5970)).
  Released versions write simple TrueType / Type1 fonts.
- `/ActualText` per cluster when a glyph starts a multi-glyph cluster or was registered with
  different text ([#L6438-L6508](https://github.com/LibreOffice/core/blob/40a48f569f9461343861b45fb5696a63c60af048/vcl/source/pdf/pdfwriter_impl.cxx#L6438-L6508));
  since 6.1 (tdf#66597, [`c688b01`](https://github.com/LibreOffice/core/commit/c688b01d9102832226251fc84045408afe392459)).
- 26.8.2.2: the first glyph of a cluster keeps the whole cluster text in ToUnicode, as krilla
  does ([26.8.2.2 #L5987-L6029](https://github.com/LibreOffice/core/blob/9dea406ab7695df6325b11b0e19fdca8db4b7276/vcl/source/pdf/pdfwriter_impl.cxx#L5987-L6029)).
  Measured here: krilla and LibreOffice write identical entries for Niramit
  (ข → "ขำ", ส → "สำ", ก → "ก้ำ").
- master, tdf#171737 ([`0162dbc`](https://github.com/LibreOffice/core/commit/0162dbc58c6e82be9104405bf4c6310652025519),
  2026-07-24) drops the ToUnicode entry whenever `/ActualText` is used. Commit message:
  "Tools that don't support /ActualText are broken and can't be helped anyway". (verified)

## XeTeX / xdvipdfmx

- xdvipdfmx only sees glyph ids. ToUnicode per CID, in this order: inverse cmap (non-PUA),
  reversed GSUB single/alternate/ligature, glyph names, then PUA and presentation forms
  ([tt_cmap.c#L1041-L1205](https://github.com/TeX-Live/texlive-source/blob/4387e30b6c5e9f45b192476533bfaf12cd0764d9/texk/dvipdfm-x/tt_cmap.c#L1041-L1205),
  [tt_gsub.c#L1981-L2018](https://github.com/TeX-Live/texlive-source/blob/4387e30b6c5e9f45b192476533bfaf12cd0764d9/texk/dvipdfm-x/tt_gsub.c#L1981-L2018)). (order verified)
- `\XeTeXgenerateactualtext` (TeX Live 2016, off by default) wraps each word in one
  `/ActualText` span ([xetex.web#L30251-L30262](https://github.com/TeX-Live/texlive-source/blob/4387e30b6c5e9f45b192476533bfaf12cd0764d9/texk/web2c/xetexdir/xetex.web#L30251-L30262),
  [dvi.c#L2004-L2031](https://github.com/TeX-Live/texlive-source/blob/4387e30b6c5e9f45b192476533bfaf12cd0764d9/texk/dvipdfm-x/dvi.c#L2004-L2031)).

## LuaTeX / luaotfload

- Core: each glyph's text comes from the first character that uses it
  ([tounicode.c#L608-L692](https://github.com/TeX-Live/texlive-source/blob/4387e30b6c5e9f45b192476533bfaf12cd0764d9/texk/web2c/luatexdir/font/tounicode.c#L608-L692)).
- Harf mode: cluster text on the first glyph; a multi-glyph cluster, or text that differs from
  what the glyph already has, gets `/ActualText`; unused glyphs fall back to cmap
  ([luaotfload-harf-plug.lua#L958-L980](https://github.com/latex3/luaotfload/blob/f0d45e3d15429f1a6323f02ba6b94ecd33bef157/src/luaotfload-harf-plug.lua#L958-L980),
  [#L1125-L1150](https://github.com/latex3/luaotfload/blob/f0d45e3d15429f1a6323f02ba6b94ecd33bef157/src/luaotfload-harf-plug.lua#L1125-L1150)).
  Virtual glyph copies exist only for color glyphs.

## Skia (Chrome print to PDF)

- Type0 Identity-H, ToUnicode from the reversed cmap plus a map for glyphs without a cmap code
  point; `/ActualText` for every cluster that isn't one glyph matching its reversed-cmap text
  ([SkPDFDevice.cpp#L1024-L1070](https://github.com/google/skia/blob/a6c6ea6d7f1fecf5bd71d622744c0918cc6789c1/src/pdf/SkPDFDevice.cpp#L1024-L1070)).
- Type3 only for font/rendering reasons (CFF-based OpenType, variable fonts, ...), never for
  text ([SkPDFFont.cpp#L332-L400](https://github.com/google/skia/blob/a6c6ea6d7f1fecf5bd71d622744c0918cc6789c1/src/pdf/SkPDFFont.cpp#L332-L400)).
  Seen here: Chrome's Kinnari (CFF) output is Type3.

## cairo

- Subset table keyed by glyph index only; text set on first use; other clusters get
  `/ActualText` ([cairo-scaled-font-subsets.c#L417-L486](https://gitlab.freedesktop.org/cairo/cairo/-/blob/07adef44b00a9765e9bdb92c4e6f3772debc83c2/src/cairo-scaled-font-subsets.c#L417-L486),
  [cairo-pdf-operators.c#L1362-L1455](https://gitlab.freedesktop.org/cairo/cairo/-/blob/07adef44b00a9765e9bdb92c4e6f3772debc83c2/src/cairo-pdf-operators.c#L1362-L1455)).
  Not measured here.

## HarfBuzz Thai shaper

- U+0E33 is decomposed into NIKHAHIT + SARA AA and merged into the previous cluster
  ([hb-ot-shaper-thai.cc#L335-L364](https://github.com/harfbuzz/harfbuzz/blob/9644ff2a0f4ec0e0185438b052e28866e18cf761/src/hb-ot-shaper-thai.cc#L335-L364)),
  so per-glyph mapping yields U+0E4D U+0E32: NFKC-equal to U+0E33, not NFC-equal.

## krilla (main `67b44f79`)

- `GlyphSpanner` sets a glyph's text only when the glyph has none yet; inside one cluster only the
  first glyph gets the cluster text, the others get nothing, and the cluster goes in `/ActualText`
  ([text/group.rs#L97-L143](https://github.com/LaurenzV/krilla/blob/67b44f7973fd1a2ac97f75c1ad17a7a0b3a469bb/crates/krilla/src/text/group.rs#L97-L143)). A glyph keeps the text of its first
  use for the whole document. (verified)
- When a validator requires code point mappings, every glyph in the cluster gets the full cluster
  text instead. The source comment says this "will result in worse copy-pasting in viewers that
  don't support `ActualText`" ([text/group.rs#L131-L140](https://github.com/LaurenzV/krilla/blob/67b44f7973fd1a2ac97f75c1ad17a7a0b3a469bb/crates/krilla/src/text/group.rs#L131-L140)). Called from
  [content.rs#L720-L742](https://github.com/LaurenzV/krilla/blob/67b44f7973fd1a2ac97f75c1ad17a7a0b3a469bb/crates/krilla/src/content.rs#L720-L742). Validators that require it: PDF/A-1a, 2a, 2u,
  3a, 3u, 4, 4e, 4f ([configure/validate.rs#L727-L739](https://github.com/LaurenzV/krilla/blob/67b44f7973fd1a2ac97f75c1ad17a7a0b3a469bb/crates/krilla/src/configure/validate.rs#L727-L739)) and
  PDF/UA-1 ([#L1169-L1173](https://github.com/LaurenzV/krilla/blob/67b44f7973fd1a2ac97f75c1ad17a7a0b3a469bb/crates/krilla/src/configure/validate.rs#L1169-L1173)). (verified)
- A glyph without an entry is a validation error under those validators
  ([text/cid.rs#L40-L52](https://github.com/LaurenzV/krilla/blob/67b44f7973fd1a2ac97f75c1ad17a7a0b3a469bb/crates/krilla/src/text/cid.rs#L40-L52)).
- Measured with PDF/A-2u, Niramit: the ToUnicode entry of SARA UEE (◌ื) is "มื"; the cluster is
  also wrapped in `/ActualText` "มื". MuPDF, which honors `/ActualText`, then extracts "เมืือง"
  for "เมือง". `out_matrix/krilla-a2u/Niramit/real.pdf`, line 2.

## HarfBuzz Thai shaper (where the test cases come from)

- Consonant classes for the PUA fallback: AC (ascender: ป ฝ ฟ; ฬ is commented out), RC (removable
  descender: ญ ฐ), DC (strict descender: ฎ ฏ), NC (the rest)
  ([hb-ot-shaper-thai.cc#L50-L60](https://github.com/harfbuzz/harfbuzz/blob/9644ff2a0f4ec0e0185438b052e28866e18cf761/src/hb-ot-shaper-thai.cc#L50-L60)).
- Mark classes: AV (U+0E31, U+0E34-0E37, U+0E47, U+0E4D-0E4E), BV (U+0E38-0E3A), T
  (U+0E48-0E4C) ([#L74-L85](https://github.com/harfbuzz/harfbuzz/blob/9644ff2a0f4ec0e0185438b052e28866e18cf761/src/hb-ot-shaper-thai.cc#L74-L85)).
- The above and below state machines choose a shifted or descender-less glyph from consonant
  class x mark sequence ([#L165-L217](https://github.com/harfbuzz/harfbuzz/blob/9644ff2a0f4ec0e0185438b052e28866e18cf761/src/hb-ot-shaper-thai.cc#L165-L217)). These are the
  contexts in which a font draws a different glyph for the same character, so `cases.py`
  crosses every consonant class with every mark stack.
- SARA AM: NIKHAHIT is moved before the above-base marks
  ([#L281-L300](https://github.com/harfbuzz/harfbuzz/blob/9644ff2a0f4ec0e0185438b052e28866e18cf761/src/hb-ot-shaper-thai.cc#L281-L300)), so ก่ำ shapes as ก ◌ํ ◌่ า and
  per-glyph mapping yields กํ่า (U+0E01 U+0E4D U+0E48 U+0E32).
- HarfBuzz's own SARA AM test inputs:
  [sara-am.tests](https://github.com/harfbuzz/harfbuzz/blob/9644ff2a0f4ec0e0185438b052e28866e18cf761/test/shape/data/in-house/tests/sara-am.tests) (copy in
  `realtext/hb-sara-am.tests`; Thai and Lao inputs split by code block).

## WTT 2.0 validity (libthai `e11aab1d`)

- Character classes `TACchtype_` and the input/output sequence table `TACio_op_` (WTT 2.0 Table 2)
  ([thctype/wtt.c#L29-L86](https://github.com/tlwg/libthai/blob/e11aab1d65ca8f977e77a471dc92d07f0db02e4a/src/thctype/wtt.c#L29-L86)); `th_isaccept` with `ISC_STRICT` rejects
  RJ and SR pairs ([thinp/thinp.c#L46-L63](https://github.com/tlwg/libthai/blob/e11aab1d65ca8f977e77a471dc92d07f0db02e4a/src/thinp/thinp.c#L46-L63)). `cases.py` ports both and
  labels each case. Most of HarfBuzz's sara-am.tests inputs are not valid WTT (22 of 24 after
  removing duplicates of the matrix); `MATRIX.md` reports them as their own group.

## Real text

Wikipedia, CC BY-SA 4.0, fetched with the TextExtracts API; revision ids are stored in
`realtext/*.json`: th ภาษาไทย 13360779, th กรุงเทพมหานคร 13376800, th ข้าว 12429953,
lo ພາສາລາວ 133791. `cases.py` keeps lines of at most 60 characters that every font can draw.

Lines marked "verified" were re-checked by hand against the pinned source; the rest come from
one source-reading pass with the permalinks above.
