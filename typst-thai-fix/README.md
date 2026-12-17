# Thai and Lao with both fixes, and what still fails

Two fixes, built into one Typst:

- **Typst** keeps every cluster in one text item, so a raised tone mark no longer gets a text
  item of its own and the cluster's text is no longer written twice (typst#4225). Plus three
  Thai line-break fixes. [`tools/typst/thai-fixes.patch`](../tools/typst/thai-fixes.patch)
- **krilla** gives each glyph of a Thai or Lao cluster its own ToUnicode text, and keeps the
  `/ActualText` span (krilla#411).
  [`tools/krilla/perglyph-typst-pin.patch`](../tools/krilla/perglyph-typst-pin.patch), on the
  krilla commit Typst pins.

The builds are in [`builds.json`](../builds.json): `typst-1af45c6` (main), `typst-thai` (Typst
fixes), `typst-thai-krilla` (both), `typst-thai-nospan` (an experiment, below). Numbers and the
text every reader copied: [results/results.md](results/results.md).

## Result

Wikipedia lines copied exactly (SARA AM copied as ◌ํ + า counted as right):

| Reader | Thai, main | Thai, both fixes | Lao, main | Lao, both fixes |
|---|---|---|---|---|
| Preview | 1% | **98%** | 2% | 40% |
| Firefox (pdf.js) | 0% | **99%** | 0% | 82% |
| Chrome (PDFium) | 81% | 91% | 68% | 70% |
| poppler | 76% | 90% | 51% | 51% |
| MuPDF | 58% | **100%** | 72% | 95% |
| pypdf | 0% | **99%** | 0% | 38% |

The Typst fix alone takes Thai to 91% in Chrome, 90% in poppler and 100% in MuPDF. Preview,
Firefox and pypdf need the krilla fix too.

## What still fails, and why

I made each failure as small as I could and edited the PDF by hand to test one cause at a time
(sections 2 and 3 of the results).

### poppler adds a space after a tall consonant with a mark (Kinnari, Niramit)

`เป็น` copies as `เป็ น`. Kinnari moves the mark on ป left so it clears the consonant's tail.
poppler measures the gap from the last thing drawn, the mark, to the next letter, finds it wide
enough for a word break, and adds a space. Every producer has this: poppler gets 54-66% of
Kinnari's lines from LibreOffice, Chrome, XeLaTeX and Quartz too (`producers` study).

### Chrome doubles a cluster with a raised mark (Noto Sans Thai)

`ทั้งสิ้น` copies as `ทั้งทั้ สิ้น`. Noto Sans Thai raises tone marks with GPOS. A PDF can't
raise one glyph inside a run of text, so the raised mark starts a text object of its own, still
inside the cluster's `/ActualText`. Chrome gives the `/ActualText` to each text object, so the
cluster comes out twice. Even `ชี` is hit: its vowel is raised by 0.03 pt.

Hand edits: without `/ActualText` Chrome puts the mark in the wrong place; raising it with text
rise (`Ts`) still makes a second text object; only drawing the mark in the same run as its
consonant, i.e. not raising it, copies right. So the PDF can't fix this. Other producers get
63-67% of Noto Sans Thai's lines in Chrome (Chrome itself 2%).

### Chrome drops a space after a cluster that ends in a mark (Noto Sans Thai)

`ธิ มี` copies as `ธิมี`, `ก มี` is fine. The space comes after an `/ActualText` span, so it is
drawn as a text object of its own, and Chrome drops a space that stands alone right after a
mark. Joined to the run before it, the space is kept.

### Lao Sangam MN: a ligature keeps the text of the first word it was used in

The font draws ຫຼ (HO + subscript LO) as one glyph, and ົ່ as one glyph. ຫຼົ່ has two such
ligatures, which krilla can't split between its glyphs, so the ຫຼ glyph gets the whole `ຫຼົ່`.
A glyph has one ToUnicode entry for the whole PDF, so every later ຫຼ copies as `ຫຼົ່` in Preview,
Firefox and pypdf: `ຫຼື` comes out as `ຫຼົ່` (krilla main) or `ຫຼົ່ື` (fix). MuPDF copies `ຫຼືື`:
its known `/ActualText` length bug ([readers](../readers/)) repeats the last glyph's text.
Deleting the ToUnicode entry of the ◌ື glyph removes the repeat.

Telling which letters a ligature stands for needs the font's GSUB table read backwards, which
the krilla fix doesn't do.

## Experiment: fewer `/ActualText` spans

The space Chrome drops is kept if the cluster before it has no `/ActualText`. So I tried
leaving the span out wherever it isn't needed: the glyphs' own texts spell the cluster exactly,
and all glyphs sit on one baseline (`typst-thai-nospan`,
[patch](../tools/krilla/perglyph-nospan-typst-pin.patch)).

It is worse. Thai: Chrome 91% → 86%, poppler 90% → 78%. Lao: Chrome 70% → 51%, poppler 51% →
61%. Without the span, poppler and Chrome rebuild the text from glyph positions: they add
spaces after marks moved left (`เสี ยง`, `เป็ น`) and reorder marks by position (`ที่` →
`ท่ี`). The span protects them from that, so krilla should keep it on every cluster.

## Run it

```sh
make builds          # or: python lib/builds.py typst-1af45c6 typst-thai typst-thai-krilla typst-thai-nospan
make typst-thai-fix
```

A Typst build with a `krilla` entry in `builds.json` checks out that krilla with its patch next
to the Typst worktree and links it in with `[patch]`. Kinnari, TH Sarabun New and the Lao
Sangam MN system font are read where they are installed.
