# typst#4225: copied text comes out doubled

I took the examples people posted in typst#4225, #7610, #8767 and krilla#411, made a PDF from
each one with two Typst builds, and copied the text back out with eight readers.

- **main**: Typst as it is (`typst-main` in `builds.json`)
- **patch**: the same Typst, changed so a cluster is not split into several text items
  (`tools/typst/keep-clusters-in-one-text-item.patch`). I made this only to test the cause. It is
  not a pull request.
- **+rewrite** (Thai only): the PDF with each glyph given its own text in ToUnicode. This is the
  krilla side of the problem (`lib/sim_perglyph.py`).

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
- `results.json`: for each example, build and reader: how many lines came out exactly right,
  the text that came out, and how far off it was (character error rate)

The short version of these results is in section A of [`../../VERIFICATION.md`](../../VERIFICATION.md).
`legacy/` is the first run, from before runs were tagged.
