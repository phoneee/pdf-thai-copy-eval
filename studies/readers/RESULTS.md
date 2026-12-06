# Reader checks (2026-12-05)

## T3. MuPDF: strlen in do_extract_within_actualtext

Source: ArtifexSoftware/mupdf master 89d33741015848d0cafdd67bf9048aaf50b89de2 (2026-12-04),
source/fitz/stext-device.c line 1436, still unchanged:

    flush_actualtext(ctx, dev, actualtext, i, i + (int)strlen(actualtext) - (span->len - end));

Repro on newest pip build (uv venv, PyMuPDF 1.28.6 / MuPDF 1.28.6):

    $ python -I studies/readers/mupdf_repro.py <out>
    MuPDF 1.28.6
    ascii: ActualText 'abc', glyphs a c          -> 'ab c'
    thai:  ActualText 'กขค', glyphs ToUnicode ก ค -> 'กขคค'
    thai2: ActualText 'กขค', glyphs ToUnicode ก ข -> 'กขค'

Still reproduces. ALREADY REPORTED upstream, so no new report:
- Bug 709791 (2026-10-06, AWAITING_REVIEW) "MuPDF PDF writer loses original Unicode for shaped
  Devanagari text": patch 2 replaces strlen() with fz_utflen(). Maintainer comment 2026-12-03:
  "I have a couple of patches based on this in testing, thanks."
- Bug 709961 (2026-11-05, UNCONFIRMED) Arabic RTL ActualText; its point 5 names the same strlen
  postfix flush.
Related, not ours: 709951 (nested ActualText), 710063 (ActualText on Form XObject glyphs).
Arabic "space before tanween" case: not checked (not cheap; not established as the same cause).

## T4. pdf.js: /ActualText

pdfjs-dist 6.5.438 (latest on npm), extractors/pdfjs_text.mjs (getTextContent):

| file | ActualText | ToUnicode-only expectation | pdf.js |
|---|---|---|---|
| mupdf-repro thai.pdf | กขค | ก ค | 'กค' |
| mupdf-repro thai2.pdf | กขค | ก ข | 'กข' |
| mupdf-repro ascii.pdf | abc | a c (no ToUnicode) | 'ac' |
| thread_cases/issue/krilla main - Sarabun.pdf | สา / ตำ | | 'สา\nตำ\x04า' |
| thread_cases/megacare/Typst 0.15.1 - Sarabun.pdf | | | 'กซึ่\x03ซึ่ งก กขึ้\x03ขึ้ นก กสิ่ซึ่ งก กครั้\x0eขึ้งก\nก\x0eขึ้น ครั้\x0eขึ้ง' |

/ActualText is still ignored: output equals the ToUnicode mapping; unmapped glyphs come out as
chr(CID) (\x03, \x04, \x0e).

Upstream: issue #12237 open. PRs: #22315 (abgrad, open, "Apply the /ActualText of marked content
in getTextContent (issue 12237)", rebuilt on #22607, needs #22676); #20014 (calixteman, open,
APPROVED, "Use ActualText when getting the text for the text layer"); #22473 closed as duplicate
of #22315. None merged. No new report needed.
