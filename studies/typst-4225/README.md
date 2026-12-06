# typst#4225: doubled text when copying from Typst PDFs

The cases reported on typst#4225, #7610, #8767 and krilla#411, each compiled with two Typst builds
and read with eight text readers.

- **main**: Typst main (`typst-main` in `builds.json`)
- **patch**: the same commit with each cluster kept in one text item (`typst-main-patch`,
  `tools/typst/keep-clusters-in-one-text-item.patch`)
- **+rewrite** (Thai only): the PDF with only its ToUnicode entries rewritten one character per
  glyph, the krilla#411 part (`lib/sim_perglyph.py`)

Run: `make typst-4225`. Fonts come from `fonts/` only, so the run does not depend on what is
installed.

## A run's files (`runs/<id>/`)

- `run.json`: harness commit, reader versions, and the commit and patch of both Typst builds
- `cases/<case>.typ`: the source of each case, as reported
- `cases/<case>-<build>.pdf`: the PDF from each build
- `results.json`: per case and build, for each reader: lines that match the source exactly, the
  extracted lines, and the character error rate

## Quick look (no build needed)

```sh
cd runs/<id>/cases
pdftotext 411-megacare-sarabun-main.pdf -    # กซึ่ซึ่งก …  (doubled)
pdftotext 411-megacare-sarabun-patch.pdf -   # กซึ่งก …    (exact)
```

The summary of these results, with the limits, is in section A of [`../../VERIFICATION.md`](../../VERIFICATION.md).
`legacy/` holds the first run, made before runs were tagged (pdf.js 4.10.38).
