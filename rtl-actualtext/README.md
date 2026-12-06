# Arabic ligatures copy reversed

In the IBM Plex Sans Arabic case from typst#4225, `في` copies as `يف` and `غير` as `غري` in
PDFium, poppler and MuPDF. Preview copies them right.

What the PDF holds: krilla draws a right-to-left run in visual order inside `/ReversedChars`, and a
ligature glyph has its text in logical order in ToUnicode (`في`). PDFium, poppler and MuPDF reverse
the whole run character by character, so the two letters inside the ligature end up swapped.
Preview keeps each glyph's text together.

I rewrote the Typst PDFs three ways (`run.py`) and counted the source words that come out exactly,
over all 6 Arabic, Persian and Urdu cases (23 words), Typst main:

| Variant | Preview | pdf.js | PDFium | poppler | MuPDF | pypdf |
|---|---|---|---|---|---|---|
| as Typst made it | 15 | 10 | 13 | 11 | 12 | 3 |
| each ligature in its own `/ActualText` | 15 | 10 | 14 | 11 | 12 | 3 |
| each run as one `/ActualText`, no `/ReversedChars` | 15 | 10 | 2 | 2 | 1 | 3 |
| ligature text reversed in ToUnicode | 12 | 12 | 17 | 15 | 14 | 1 |

- Writing the ligature text reversed fixes the ligatures in PDFium, poppler and MuPDF, and breaks
  them in Preview and pypdf. The readers disagree, so no ToUnicode choice is right in all of them.
- `/ActualText` does not help: PDFium, poppler and MuPDF reverse the `/ActualText` of a
  right-to-left run as well.
- Exact lines don't change in any variant, because these cases also have other errors (a shadda
  glyph mapped twice, digits and spaces moved, lines split).

I can't read Arabic, Persian or Urdu; words are compared with the source text by script.
Run with `make rtl-actualtext` after `make typst-4225`. Full tables: `results/results.md`.
