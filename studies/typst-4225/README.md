# typst#4225: copied text comes out doubled

I took the examples people posted in typst#4225, #7610, #8767 and krilla#411, made a PDF from
each one with two Typst builds, and copied the text back out with eight readers.

- **main**: Typst as it is (`typst-main` in `builds.json`)
- **patch**: the same Typst, changed so a cluster is not split into several text items
  (`tools/typst/keep-clusters-in-one-text-item.patch`). I made this only to test the cause. It is
  not a pull request.
- **+rewrite** (Thai only): the PDF with each glyph given its own text in ToUnicode. This is the
  krilla side of the problem (`lib/sim_perglyph.py`).

## Results

Lines that copy exactly, Typst main → patch. From run `20261206-0450-62e151fde`; all eight readers
are in [`results.md`](runs/20261206-0450-62e151fde/results.md).

| Script | Case (where it was reported) | Font | poppler | MuPDF | Chrome (PDFium) | Preview |
|---|---|---|---|---|---|---|
| Thai | `กซึ่งก กขึ้นก ...` (krilla#411) | Sarabun | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 1 of 2 |
| Thai | same | Niramit | 1 → 2 of 2 | 0 → 2 of 2 | 1 → 2 of 2 | 0 → 1 of 2 |
| Thai | same | Noto Sans Thai | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 0 of 2 | 0 → 1 of 2 |
| Thai | same, PDF/UA-1 | Sarabun | 0 → 2 of 2 | 0 → 1 of 2 | 0 → 2 of 2 | 0 → 0 of 2 |
| Thai | #7610 | Sarabun | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 0 of 1 |
| Thai | #7610 | Noto Sans Thai | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| Latin | DIN 91379 (#8767) | default | 0 → 6 of 6 | 0 → 6 of 6 | 0 → 1 of 6 | 0 → 0 of 6 |
| Latin | Monégasque (#8767) | default | 0 → 0 of 1 | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 1 of 1 |
| Devanagari | first post (Siddhanta isn't free) | Noto Sans Devanagari | 0 → 1 of 2 | 1 → 2 of 2 | 1 → 1 of 2 | 0 → 0 of 2 |
| Khmer | #4225 | Noto Sans Khmer | 0 → 2 of 2 | 0 → 1 of 2 | 0 → 2 of 2 | 0 → 0 of 2 |
| Bengali | #4225, PDF/UA-1 | Noto Sans Bengali | 0 → 0 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 0 of 1 |
| Arabic | #4225 | Amiri | 1 → 1 of 1 | 1 → 1 of 1 | 0 → 0 of 1 | 1 → 1 of 1 |
| Arabic | #4225 | Scheherazade New | 0 → 1 of 1 | 1 → 1 of 1 | 0 → 0 of 1 | 0 → 1 of 1 |
| Arabic | #4225, PDF/UA-1 | Noto Naskh Arabic | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| Persian | #4225, PDF/UA-1 | Noto Naskh Arabic | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| Urdu | #4225, PDF/UA-1 | Noto Nastaliq Urdu | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| Arabic | #4225, PDF/A-2a | IBM Plex Sans Arabic | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |

What this says:

- The patch fixes Thai and the DIN 91379 Latin lines in poppler and MuPDF, and helps Khmer and the
  Devanagari example.
- Preview reads only ToUnicode, so the patch alone is not enough there. With the krilla ToUnicode
  rewrite added, Thai copies right in Preview too (`+rewrite` rows in `results.md`).
- The Arabic, Persian and Urdu cases in PDF/UA-1 and PDF/A-2a hardly change. They have another cause.

Run it with `make typst-4225`. It uses only the fonts in `fonts/`, so it doesn't depend on what
is installed on your computer.

## Try it without building anything

Open the latest folder in `runs/`, go to `cases/`, and run:

```sh
pdftotext 411-megacare-sarabun-main.pdf -    # กซึ่ซึ่งก ...  doubled
pdftotext 411-megacare-sarabun-patch.pdf -   # กซึ่งก ...    correct
```

## What's in a run folder

- `run.json`: which versions were used (this repo, the readers, both Typst builds)
- `cases/*.typ`: each example as it was posted
- `cases/*-main.pdf`, `cases/*-patch.pdf`: the PDF from each build
- `results.md`: the table above, for all eight readers and the `+rewrite` PDFs
- `results.json`: for each example, build and reader: how many lines came out exactly right,
  the text that came out, and how far off it was (character error rate)

The short version of these results is in section A of [`../../VERIFICATION.md`](../../VERIFICATION.md).
`legacy/` is the first run, from before runs were tagged.
