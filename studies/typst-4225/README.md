# typst#4225: doubled text when copying from Typst PDFs

Cases reported on typst#4225, #7610, #8767 and krilla#411, each compiled with two Typst builds and read with eight text extractors.

- **main**: Typst main `695ff9bbe`, unchanged
- **patch**: main with each cluster kept in one text item (`patches/typst-keep-clusters-in-one-text-item.patch`)
- **+rewrite**: the PDF with only its ToUnicode entries rewritten one character per glyph (the krilla#411 part, see `sim_perglyph.py`)

## Files

- `cases/<case>.typ`: the source of each case, taken from the reports
- `cases/<case>-<build>.pdf`: the PDF from each build
- `results.json`: per case and build, for each reader, the lines that match the source exactly, the misses and the character error rate
- `reporter_cases.py`: regenerates all of the above

## Quick look (no build needed)

```sh
pdftotext cases/411-megacare-sarabun-main.pdf -    # กซึ่ซึ่งก …  (doubled)
pdftotext cases/411-megacare-sarabun-patch.pdf -   # กซึ่งก …    (exact)
```

The summary of these results, with the limits, is in section A of [`../VERIFICATION.md`](../VERIFICATION.md).
