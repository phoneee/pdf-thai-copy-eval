# Verification before any upstream post (2026-12-05)

Nothing here has been posted. Every number below comes from a run on 2026-12-05, before runs were tagged; the
tagged reruns of 2026-12-06 (`studies/*/runs/`) give the same exact-line counts, except pdf.js, which those used at
4.10.38 for sections A and B and now 6.5.438.

## A. Typst patch: keep each cluster in one text item

Patch: `tools/typst/keep-clusters-in-one-text-item.patch`, against typst main `695ff9bbe` (still main on 2026-12-05).

Text items are split by the vertical offset of each cluster's **base**: the first glyph with an advance, or the first glyph if none has one. The cluster's other glyphs carry their offset relative to the base, converted from the context size to the glyph size.

An earlier version keyed items on the cluster's first glyph (fix2). In right-to-left text that glyph is often a zero-width dot or mark with an offset, so the whole item moved off the baseline. That changed MuPDF's word order for Scheherazade New: `إلى «صحيفة» مفرد نسبة`. Keying on the base glyph (fix3) restores the order.

### Code and tests

- Consumers of `Glyph::y_offset` / `TextItem`, all Y-up and per glyph:
  - typst-render, typst-svg, typst-pdf
  - `TextItem::bbox`, used for tagged-PDF bboxes
  - typst-ide `jump`, which uses x positions only
- `cargo test --workspace --exclude typst-tests`: all pass.
- `rustfmt --check` passes. `cargo clippy -p typst-layout` shows no warnings.
- typst-tests: **3891 passed, 8 mismatched**. The 8 are columns-rtl, math-accent-show-rule-2, math-accent-show-rule-3, par-hanging-indent-rtl, quote-dir-align, quote-dir-author-pos, par-first-line-indent and text-copy-paste-ligatures.
  - PNG render refs are unchanged.
  - PDF and SVG differ only by hash: the 8 PDFs at 300 dpi have max pixel difference 0.
  - `pdftags/quote-dir-align.yml` and `pdftags/quote-dir-author-pos.yml` each lose 2 `Content` entries (MCIDs). There are fewer text runs for `مرحبًا`, and no content is missing.
  - Extracted text loses its duplicates:

    | Test | main | patch |
    |---|---|---|
    | Arabic | `مرحًبًبا` | `مرحًبا` |
    | math-accent-show-rule-2 | `x̂x̂` | `x̂` |
    | math-accent-show-rule-3 | `x̀x̀` | `x̀` |

  - Refs need `--update` in a PR. The originally failing set from commit 1aa7ec4 (19 tests) passes on unpatched main.
- veraPDF 1.30 passes for all PDF/UA-1 and PDF/A-2a files, main and patch. These are the 2 quote tests and the reporter cases.

### Rendering (base vs fix3, every document below, PDF via pdftoppm 144 dpi, PNG export 144 ppi, SVG via rsvg)

- Documents covered:
  - 17 reporter cases
  - 12 multi-script corpora
  - 3 Thai books (251, 484 and 496 pages)
  - the superscript / mark sample
- PDF: max diff 0 everywhere.
- PNG: max diff 1/255.
- SVG: max diff 17/255 (books) and ≤4 elsewhere, which is antialiasing.
- No pixel anywhere differs by more than 64.
- Page counts are identical.

### Speed and size

NotoSansThai book (484 pages, debug build): 1.72 s main vs 1.70 s patch. The PDF goes from 3,128,666 to 2,838,734 bytes (−9%), because there are fewer text objects.

### Reported cases (`studies/typst-4225/run.py`, `runs/<id>/results.json`)

Line-exact counts per reader (Preview, pdf.js, PDFium, poppler, poppler -raw, MuPDF, pypdf, pdfminer), plus the character error rate.

Fixed by the patch:

| Case | Reader | main | patch |
|---|---|---|---|
| typst#7610, Thai (Noto Sans Thai / Sarabun) | poppler, MuPDF | 0/1 | 1/1 |
| typst#7610, Thai (Sarabun) | PDFium | 0/1 | 1/1 |
| typst#8767, DIN 91379 (6 lines) | poppler | 0/6 | 6/6 |
| typst#8767, DIN 91379 (6 lines) | MuPDF | 0/6 | 6/6 |
| typst#8767, Monégasque | MuPDF, Preview | `Niculi̍i̍n sü̍ü̍bitu` | exact |
| typst#4225, EdgeGreg Bengali UA-1 | PDFium, MuPDF | `শিক্ষার্থীর্থীর নাম` | exact |
| typst#4225, Khmer | PDFium, poppler | 0/2 | 2/2 |
| typst#4225, OP Devanagari | MuPDF | 1/2 | 2/2 |
| typst#4225, Naskh UA-1 | poppler | 0/1 | 1/1 |
| typst#4225, Scheherazade | Preview, poppler | 0/1 | 1/1 |
| krilla#411, megacare (all 3 fonts) | poppler, MuPDF | 0–1/2 | 2/2 |
| krilla#411, megacare (Niramit, Sarabun) | PDFium | 0–1/2 | 2/2 |

The OP's font is Siddhanta, which is not free, so Noto Sans Devanagari was used.

Known limits, to state in any PR:

1. **Readers that use only ToUnicode (pypdf, pdfminer) are still wrong.**
   - Before the patch they read doubled text. After it they read unmapped glyph codes (`\x07`, `(cid:7)`), because the mark is now inside the span and krilla gives non-first glyphs of a span no ToUnicode entry.
   - Exact-line counts stay 0. pypdf's error rate drops (e.g. 0.59→0.31), while pdfminer's rises because each `(cid:N)` is long.
   - The fix is on the krilla side. With the krilla ToUnicode rewrite (sim_perglyph) on top of the patch, every Thai case is exact in Preview, pdf.js, PDFium, poppler, MuPDF and pypdf. The exception is PDFium with Noto Sans Thai, a PDFium cluster split (see below).
2. **Right-to-left order problems remain.** They are a separate issue, partly krilla#501 and readers.
   - Persian: no reader is exact before or after.
   - Nastaliq: no reader is exact before or after. MuPDF error rate goes 0.33→0.73 (the first word moves to the end) and poppler 0.87→0.67.
   - Naskh in PDFium: 0.20→0.40. PDFium cuts RTL lines into pieces both before and after.
   - The corpus "Noto Naskh in Chrome 1→0/4" is the same fragmentation: main's single exact line was a line that happened not to be cut, and the patch removes doubled letters (`يي`, `ببسم`).
3. **poppler inserts a space before a mark-bearing cluster** (`sü̍ bitu`, `শিক্ষার্থী র`) where the patch removed the doubling. This is likely the span-box offset that krilla#501 describes; not verified in code.
4. **PDFium with Noto Sans Thai** still splits some clusters, with or without the patch (megacare 0/2, book 10.8% of words).

### Scripts corpus and Thai books (fix3 = fix2 in every cell)

- Thai books, % of Thai words wrong:
  - Sarabun: Chrome/poppler/MuPDF go from 7.4/21.7/36.3 to 0/0/0.
  - Noto Sans Thai: poppler/MuPDF go from 15.0/85.6 to 0/0.
  - DBNarai: unchanged (0), because it has no Thai GPOS.
- Lao (Noto Sans Lao), MuPDF: 16→34/35.
- Bengali (Noto Serif): Chrome 59→66/66, poppler 59→64, MuPDF 49→55.
- Devanagari (Noto Serif), poppler: 2→5/6.
- Khmer and Myanmar (system fonts): unchanged.

## B. krilla branch: keep the /ActualText span (`studies/krilla-span/run.py`; the exploratory variants below are in `legacy-results.json`)

Producers:
- krilla main `b34af92`
- the branch `feat/complex-script-copy` `9766875`
- `branch+span`: the span is always kept, including around dup-CID (aliased) clusters
- `branch+span-noalias`: the span is kept except around aliased clusters

All are built from scratch copies. The branch itself is unchanged.

Thai corpus (23 lines) and demo sentences (9). Results are Preview / pdf.js / PDFium / poppler / MuPDF / pypdf:

| Font | main | branch | branch+span |
|---|---|---|---|
| Sarabun | 1/0/19/21/23/0 | 16/22/15/17/19/17 | 16/22/19/21/23/17 |
| Noto Sans Thai | 1/0/13/21/23/0 | 15/23/9/16/18/17 | 15/23/13/21/22/17 |
| Niramit | 1/0/18/20/23/0 | 16/22/14/11/19/15 | 16/22/18/20/23/15 |
| Noto Serif Thai | 1/0/17/21/23/0 | 15/23/12/14/18/16 | 15/23/17/21/22/16 |

- `branch+span` is equal to or better than the branch in every cell. PDFium and poppler return to krilla main's level; MuPDF does too except Noto Sans Thai and Noto Serif Thai at 22/23.
- The remaining MuPDF miss is `น้ำ ค่ำ` read as `น้ำ้ำ ค่ำ่ำ`. This is MuPDF's strlen bug, which doubles the end of a span whose text matches the glyphs' ToUnicode. It is already reported as Bugzilla 709791, with patches in testing as of 2026-12-03.
- `branch+span-noalias` scores the same as the branch everywhere. So all of the branch's span dropping that matters is in the aliased (dup-CID) path.
- Lao, Devanagari, Khmer, Bengali and Myanmar through krilla directly: the branch equals main. The Bengali, Lao and Myanmar duplicate marks seen earlier came from the krilla-060 backport via Typst 0.14.2, and do not reproduce on the branch directly.
- Earlier wording, to correct in drafts: "the branch makes poppler read นั้น as น้ัน" was measured through Typst 0.14.2 + krilla-060. On the branch directly, that line is correct in poppler.
- On the branch directly, the poppler lines it loses (Sarabun 21→17, Niramit 20→11) are not reordered marks. They are U+2060, the joiner the branch writes for the first component of an aliased SARA AM cluster (`ต⁠ำ`). Without the span, readers that honor spans fall back to that ToUnicode.
- `branch+span-noalias` equals the branch. So dropping the span on ordinary distributed base + mark clusters had no measurable effect in these readers.
- This data therefore does **not** support a claim against krilla#501's direction (2) (no span when each glyph has its own ToUnicode). No comment on #501 should be based on it.
- Issue case ตำ (`studies/thread-411`, case `issue`) with branch-final: PDFium, poppler and MuPDF read ตำ exactly in all 4 glyf fonts (the branch put U+2060 in all four readers). Preview still gets ต + U+2060 + ำ, and pdf.js gets ตำ. Kinnari (CFF) is unchanged from main.

## C. Readers (`studies/readers/RESULTS.md`)

- **MuPDF**: the strlen bug is still on master `89d33741` and PyMuPDF 1.28.6 (`กขค` → `กขคค`). It is already reported:
  - Bugzilla 709791 (Devanagari), with a patch replacing strlen by fz_utflen; maintainer on 2026-12-03: patches in testing.
  - Bugzilla 709961 (Arabic) also names it.
  - No new report is needed. At most, add the Thai repro.
- **pdf.js 6.5.438** (latest release, 2026-11-01): ignores /ActualText, which is what the measurements here use. Update 2026-12-06: pdf.js#12237 was closed on 2026-12-05 by #22686 ("Use the ActualText of a marked-content sequence in the text content", merged into master as `6e0c4dd10`). #22315 and #20014 were closed without merging. Firefox will read /ActualText once this ships in a release; not yet measured.
- **poppler**: #1798 (RTL marks before their base), #426 and #173 (ActualText placement and spaces) are all open.

## D. Clean krilla branch for linking (2026-12-06)

Branch `complex-script-copy` on krilla main `b34af92`, two commits: `f200a92` (per-glyph ToUnicode, group.rs) and `e36138f` (alias CIDs with the span kept, content.rs/cid.rs). Ported over upstream's palette change (#497) by passing `font_palette` through. `cargo test --workspace`, clippy (no new warnings), `cargo fmt --check`, `cargo doc` and feature checks pass; commit 1 alone also passes its tests. `check.py` producer `new-branch`: identical to `branch-final` in all 15 sets.
