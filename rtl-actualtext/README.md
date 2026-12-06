# Arabic ligatures copy reversed

## The problem

Arabic fonts often draw two letters as one shape (a ligature). In the IBM Plex Sans Arabic case
from typst#4225, two of them copy with their letters swapped in Chrome (PDFium), poppler and
MuPDF:

- `في` comes out as `يف`
- `غير` comes out as `غري`

Preview copies them right.

## Why

- Arabic is read right to left. krilla writes the shapes left to right, the way they sit on the
  page, and marks the run `/ReversedChars`: "reverse this to get reading order".
- A ligature shape stores its text the normal way, in reading order: `في`.
- Chrome, poppler and MuPDF reverse the whole run letter by letter. That also reverses the two
  letters inside the ligature, so `في` becomes `يف`.
- Preview reverses the shapes but keeps each shape's text as it is, so it gets it right.

## What I tried

I changed the Typst PDFs in three ways (`run.py`) and counted how many words copy out exactly.
23 words, from the 6 Arabic, Persian and Urdu cases, Typst main:

| PDF | Preview | Firefox | Chrome | poppler | MuPDF | pypdf |
|---|---|---|---|---|---|---|
| As Typst made it | 15 | 10 | 13 | 11 | 12 | 3 |
| Ligature text stored backwards | 12 | 12 | **17** | **15** | **14** | 1 |
| Each ligature given its own text with `/ActualText` | 15 | 10 | 14 | 11 | 12 | 3 |
| Each run given its text with `/ActualText`, no `/ReversedChars` | 15 | 10 | 2 | 2 | 1 | 3 |

## What it means

- **Storing the text backwards** fixes Chrome, poppler and MuPDF, but breaks Preview and pypdf.
  The apps disagree, so no way of storing it is right in all of them.
- **`/ActualText`** doesn't help. Chrome, poppler and MuPDF reverse that text too.
- **Whole lines** don't get better in any version. These lines have other errors as well: a
  mark (shadda, `ّ`) copied twice, numbers and spaces moved, lines split in two.

I can't read Arabic, Persian or Urdu. Words are compared with the source text by script.

Run it with `make rtl-actualtext` (after `make typst-4225`). Every line, per case:
[`results/results.md`](results/results.md).
