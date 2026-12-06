# pdf-thai-copy-eval

## Start here

| Question | Read |
|---|---|
| Why does copied Thai text come out doubled in PDFs made with Typst? (typst#4225) | [`evidence/typst-4225/`](evidence/typst-4225/) and section A of [`evidence/VERIFICATION.md`](evidence/VERIFICATION.md) |
| How do krilla, LibreOffice, LaTeX, Chrome and Quartz compare? (krilla#411) | [Illustrated report](https://phoneee.github.io/pdf-thai-copy-eval/report/), then [RESULTS.md](RESULTS.md) and [MATRIX.md](MATRIX.md) |
| What was checked before anything was posted upstream? | [`evidence/VERIFICATION.md`](evidence/VERIFICATION.md) |

Everything else in this repository is the code that produces those results.

Measures whether text copied/extracted from a PDF equals the text that was typeset,
for complex-script text (mainly Thai), across PDF producers and PDF text readers.
Built to answer the question in [krilla#411](https://github.com/LaurenzV/krilla/issues/411):
how do LibreOffice and LaTeX handle glyphs whose text depends on context, and do they
modify fonts to do it?

Results: [RESULTS.md](RESULTS.md) (hand corpus) and [MATRIX.md](MATRIX.md) (systematic cases, real text,
PDF/A-2u and PDF/UA-1, Lao). Source-code notes per producer: [SOURCES.md](SOURCES.md).

## How this was tested, and its scope

- The analysis, scripts and runs were done with the help of Claude Opus 5.5. Every number in this
  repository comes from a run of the scripts here, and the outputs are committed next to them.
- The scope follows the problems I suspected. I checked the Thai results myself as a native reader.
- Cases in other scripts (Lao, Devanagari, Bengali, Khmer, Myanmar, Arabic, Persian, Urdu, Latin
  with combining marks) are compared by machine against their source text. I cannot judge them as
  a reader; review from people who read those scripts is welcome (open an issue).
- `evidence/VERIFICATION.md` lists every check that was run before anything was posted upstream:
  the Typst test suite and pixel comparisons, veraPDF, the reporters' cases from typst#4225,
  #7610, #8767 and krilla#411 (`evidence/typst-4225/reporter_cases.py`), and the krilla
  `/ActualText` span variants (`evidence/krilla-span/check.py`).

## What is compared

- **Text**: `corpus.txt` (23 Thai lines: sara am, tone marks on upper vowels, ascender
  consonants, descender removal, thanthakhat stacks, pangrams, and the exact cases from the
  third-party report on krilla#411), plus `corpus_latin.txt` (DIN 91379 sequences,
  Monégasque, from typst#8767), `corpus_deva.txt`, `corpus_khmer.txt`, `corpus_lao.txt`.
- **Fonts**: Noto Sans Thai, TH Sarabun New (glyf); Kinnari (CFF); Niramit, Sarabun (the
  fonts from the report on krilla#411); Libertinus Serif, Noto Serif Devanagari, Khmer Sangam MN;
  Noto Sans Lao, Lao Sangam MN.
- **Producers** (`produce.py`): krilla `main`, krilla 0.8.2 (latest release), Typst 0.15.1, LibreOffice 26.8, Chrome
  (Skia), Apple Quartz/CoreText, XeLaTeX (with and without `\XeTeXgenerateactualtext`),
  LuaLaTeX (node and HarfBuzz modes), and the phoneee/krilla fork. Same page, size and
  one corpus line per output line everywhere.
- **Simulation** (`sim_perglyph.py --conservative`): krilla's own PDF with only the
  ToUnicode entries of glyphs drawn inside an `/ActualText` span rewritten to the glyph's
  nominal text (reverse cmap, then reverse GSUB single/alternate/ligature, PUA last, the
  order xdvipdfmx uses). Fonts, content streams and `/ActualText` spans are untouched.
  A glyph that GSUB also reaches as a ligature (Lao Sangam MN's niggahita+tone glyph) gets, at
  its first use, the ligature text if that makes the span's glyph texts equal the span text,
  as krilla could do since it knows the cluster text. Self-checks: `test_sim.py`, `test_norm.py`.
- **Readers** (`extract.py`): PDFKit (Preview/Safari), pdf.js (Firefox), pypdf, pdfminer.six,
  Ghostscript txtwrite ignore `/ActualText`; MuPDF, PDFium (Chrome), poppler honor it.
- **Scoring** (`score.py`): a corpus line passes if an extracted line equals it exactly
  (whitespace runs collapsed). Looser tiers also reported: Cf removed, NFKC, whitespace removed.
- **Internals** (`analyze.py`): font program type, `/ActualText` span count, ToUnicode entries
  with more than one code point, used glyphs without ToUnicode, and glyphs emitted under more
  than one code (outline-hash match against the original font, so it detects glyph
  duplication regardless of subsetting).
- **App screenshots** (`screenshots/capture.sh`): nine everyday sentences (`screenshots/demo.txt`,
  English glosses in `demo.en.txt`) in Sarabun. They cover 12 consonant-class × mark combinations
  of HarfBuzz's Thai shaper, including the places where Sarabun swaps in a variant glyph in common
  words (ascender consonant + tone or upper vowel, tone or thanthakhat above an upper vowel, ญ
  without its tail, the MAI THO + NIKHAHIT ligature in น้ำ). krilla main's PDF and the rewrite are opened in Preview,
  headless Chrome for Testing (PDFium) and the pdf.js 4.10.38 viewer; in each app Select All, Copy,
  screenshot, and the copied text and both PDFs are saved in `screenshots/out/`. `report/glyphs.py`
  then reads krilla main's PDF glyph by glyph (positions from the content stream, outlines from the
  embedded font, ToUnicode entries, `/ActualText` spans) for the page. Illustration only; no score
  comes from it.

## Systematic layer (`cases.py`, `matrix.py`)

- **Cases**, each set from a named source rather than picked by hand:
  - `thai_matrix`: consonant class × mark stack from HarfBuzz's Thai shaper
    (`hb-ot-shaper-thai.cc`: NC/AC/RC/DC × above vowel / below vowel / tone mark, plus SARA AM).
    These are the contexts in which a Thai font draws a different glyph for the same character.
  - `thai_sara_am`: every input of HarfBuzz's `test/shape/data/in-house/tests/sara-am.tests`.
  - `lao_matrix`: the same stacks for Lao (HarfBuzz shapes Lao with the Thai shaper).
  - `thai_sara_am` and `lao_sara_am` are split by code block (the file tests both scripts);
    cases a font cannot draw and duplicates of the matrix are dropped.
  - Each Thai case carries WTT 2.0 strict validity as implemented by libthai (`th_isaccept`).
- **Real text**: the first lines of Thai and Lao Wikipedia articles (CC BY-SA 4.0; titles and
  revision ids in `realtext/*.json`), lines that would not fit on one line or that a font cannot
  draw are skipped.
- **Documents per font**: one case per PDF (every glyph at its first use), all cases in one PDF
  in both orders, and the real text.
- **Extra producers**: krilla main with PDF/A-2u, Typst with PDF/A-2u and PDF/UA-1, and the
  ToUnicode-rewrite simulation applied to krilla main, Typst and krilla main PDF/A-2u.
- **PDF/A-2u validation**: veraPDF over every krilla main PDF/A-2u PDF, with and without the
  rewrite (`out_matrix/verapdf-2u.txt`, summary in MATRIX.md section 5).

## Reproduce (macOS)

Requirements: LibreOffice, Google Chrome, TeX Live (xelatex, lualatex), typst, poppler,
ghostscript, node, Xcode command line tools (swiftc), uv, Rust, veraPDF.

```sh
uv venv .venv && uv pip install --python .venv/bin/python pypdf pdfminer.six pypdfium2 pymupdf pikepdf fonttools rapidfuzz
npm install pdfjs-dist@4.10.38
curl -sSfLo fonts/Niramit-Regular.ttf https://github.com/google/fonts/raw/main/ofl/niramit/Niramit-Regular.ttf
curl -sSfLo fonts/Sarabun-Regular.ttf https://github.com/google/fonts/raw/main/ofl/sarabun/Sarabun-Regular.ttf
curl -sSfLo fonts/NotoSansLao-Regular.ttf https://github.com/notofonts/notofonts.github.io/raw/main/fonts/NotoSansLao/hinted/ttf/NotoSansLao-Regular.ttf
# (fonts/ already contains these four, plus Noto Serif Bengali; all SIL OFL 1.1, see fonts/README.md)

# krilla producer: copy producers/krilla/copy_eval.rs into crates/krilla/examples/ of a
# krilla checkout, then build into $EVAL_SCRATCH/target-up (main), $EVAL_SCRATCH/target-082
# (tag krilla-v0.8.2, checked out at $EVAL_SCRATCH/krilla-0.8.2) and $EVAL_SCRATCH/target-fork
CARGO_TARGET_DIR=$EVAL_SCRATCH/target-up cargo build --release -p krilla --example copy_eval

EVAL_SCRATCH=... ./run_all.sh
```

Fonts that may not be redistributed (TH Sarabun New, Kinnari, Noto Sans/Serif Thai as installed, system fonts) are read from
`$USER_FONTS` (default `~/Library/Fonts`) and `/System/Library/Fonts`; see `FONTS` in `produce.py`.

Verification scripts: `EVAL_SCRATCH=... .venv/bin/python evidence/krilla-span/check.py` (krilla builds as above) and
`.venv/bin/python evidence/typst-4225/reporter_cases.py <typst-main> <typst-patched> <font dirs...>`.

App screenshots (needs puppeteer with its Chrome for Testing, gh, and Accessibility + Screen
Recording permission for the terminal; Preview is driven through its menus):

```sh
EVAL_SCRATCH=... screenshots/capture.sh && .venv/bin/python report/build_page.py
```

## Notes

- MuPDF honors `/ActualText` but duplicates characters when the glyphs' own ToUnicode text matches
  the end of a non-ASCII span. `mupdf-repro/make.py` reproduces it without krilla; see MATRIX.md
  section 5.
- LibreOffice on macOS: the default `--headless` VCL backend does not see system fonts and
  silently falls back to bundled Latin fonts. `produce.py` forces `SAL_USE_VCLPLUGIN=osx`
  (the backend the GUI uses) and puts the font into the profile's `user/fonts`.
- PDFKit text is `PDFPage.string`; pdf.js text is `getTextContent()` joined on `hasEOL`.
- Acrobat was not automated (its AppleScript/JS bridge did not respond here).
