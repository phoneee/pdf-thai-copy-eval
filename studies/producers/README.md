# Producers study (krilla#411)

How do krilla, Typst, LibreOffice, XeLaTeX, LuaLaTeX, Chrome and Quartz encode Thai (and other
complex-script) text, and what does each of eight PDF readers copy out of it? Also: would changing
only krilla's ToUnicode policy fix the readers that ignore `/ActualText`?

- Run: `make producers` (about an hour; needs the tools listed in the top README). Then `make page`.
- Results: [RESULTS.md](RESULTS.md) (hand corpus), [MATRIX.md](MATRIX.md) (systematic cases, real
  text, PDF/A-2u, PDF/UA-1, Lao), the [illustrated page](https://phoneee.github.io/pdf-thai-copy-eval/studies/producers/page/).
  Each names the run it was generated from; that run's `run.json` lists every version.
- Source-code notes per producer: [SOURCES.md](SOURCES.md).

## What is compared

- **Text**: `corpus/thai.txt` (23 Thai lines: sara am, tone marks on upper vowels, ascender
  consonants, descender removal, thanthakhat stacks, pangrams, and the exact cases from the
  third-party report on krilla#411), plus `corpus/latin.txt` (DIN 91379 sequences,
  Monégasque, from typst#8767), `corpus/deva.txt`, `corpus/khmer.txt`, `corpus/lao.txt`.
- **Fonts**: Noto Sans Thai, TH Sarabun New (glyf); Kinnari (CFF); Niramit, Sarabun (the
  fonts from the report on krilla#411); Libertinus Serif, Noto Serif Devanagari, Khmer Sangam MN;
  Noto Sans Lao, Lao Sangam MN.
- **Producers** (`lib/produce.py`): krilla `main`, krilla 0.8.2 (latest release), Typst 0.15.1, LibreOffice 26.8, Chrome
  (Skia), Apple Quartz/CoreText, XeLaTeX (with and without `\XeTeXgenerateactualtext`),
  LuaLaTeX (node and HarfBuzz modes), and the phoneee/krilla fork. Same page, size and
  one corpus line per output line everywhere.
- **Simulation** (`lib/sim_perglyph.py --conservative`): krilla's own PDF with only the
  ToUnicode entries of glyphs drawn inside an `/ActualText` span rewritten to the glyph's
  nominal text (reverse cmap, then reverse GSUB single/alternate/ligature, PUA last, the
  order xdvipdfmx uses). Fonts, content streams and `/ActualText` spans are untouched.
  A glyph that GSUB also reaches as a ligature (Lao Sangam MN's niggahita+tone glyph) gets, at
  its first use, the ligature text if that makes the span's glyph texts equal the span text,
  as krilla could do since it knows the cluster text. Self-checks: `make test`.
- **Readers** (`lib/extract.py`): PDFKit (Preview/Safari), pdf.js (Firefox), pypdf, pdfminer.six,
  Ghostscript txtwrite ignore `/ActualText`; MuPDF, PDFium (Chrome), poppler honor it.
- **Scoring** (`lib/score.py`): a corpus line passes if an extracted line equals it exactly
  (whitespace runs collapsed). Looser tiers also reported: Cf removed, NFKC, whitespace removed.
- **Internals** (`lib/analyze.py`): font program type, `/ActualText` span count, ToUnicode entries
  with more than one code point, used glyphs without ToUnicode, and glyphs emitted under more
  than one code (outline-hash match against the original font, so it detects glyph
  duplication regardless of subsetting).
- **App screenshots** (`screenshots/capture.sh`): nine everyday sentences (`corpus/demo.txt`,
  English glosses in `corpus/demo.en.txt`) in Sarabun. They cover 12 consonant-class × mark combinations
  of HarfBuzz's Thai shaper, including the places where Sarabun swaps in a variant glyph in common
  words (ascender consonant + tone or upper vowel, tone or thanthakhat above an upper vowel, ญ
  without its tail, the MAI THO + NIKHAHIT ligature in น้ำ). krilla main's PDF and the rewrite are opened in Preview,
  headless Chrome for Testing (PDFium) and the pdf.js viewer (the version in `package.json`); in each app Select All, Copy,
  screenshot, and the copied text and both PDFs are saved in `screenshots/out/`. `page/glyphs.py`
  then reads krilla main's PDF glyph by glyph (positions from the content stream, outlines from the
  embedded font, ToUnicode entries, `/ActualText` spans) for the page. Illustration only; no score
  comes from it.

## Systematic layer (`corpus/cases.py`, `matrix.py`)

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
  revision ids in `corpus/realtext/*.json`), lines that would not fit on one line or that a font cannot
  draw are skipped.
- **Documents per font**: one case per PDF (every glyph at its first use), all cases in one PDF
  in both orders, and the real text.
- **Extra producers**: krilla main with PDF/A-2u, Typst with PDF/A-2u and PDF/UA-1, and the
  ToUnicode-rewrite simulation applied to krilla main, Typst and krilla main PDF/A-2u.
- **PDF/A-2u validation**: veraPDF over every krilla main PDF/A-2u PDF, with and without the
  rewrite (`runs/<id>/out_matrix/verapdf-2u.txt`, summary in MATRIX.md section 5).

## Notes

- MuPDF honors `/ActualText` but duplicates characters when the glyphs' own ToUnicode text matches
  the end of a non-ASCII span. `studies/readers/mupdf_repro.py` reproduces it without krilla; see MATRIX.md
  section 5.
- LibreOffice on macOS: the default `--headless` VCL backend does not see system fonts and
  silently falls back to bundled Latin fonts. `lib/produce.py` forces `SAL_USE_VCLPLUGIN=osx`
  (the backend the GUI uses) and puts the font into the profile's `user/fonts`.
- PDFKit text is `PDFPage.string`; pdf.js text is `getTextContent()` joined on `hasEOL`.
- Acrobat was not automated (its AppleScript/JS bridge did not respond here).
