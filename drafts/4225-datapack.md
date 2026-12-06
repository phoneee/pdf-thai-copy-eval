# Data pack for a comment on typst/typst#4225

Typst's CONTRIBUTING.md asks for contributions and descriptions in the contributor's own words, not written by AI. This file is raw material: intent, facts, numbers and links. Write the comment yourself. Do not paste this file.

## 0. Intent and ask (decide these first)

**Why post:** so the maintainers share one understanding of the doubling bug, and can fix it in the way they prefer.
1. Name the cause and the exact code.
2. Show that one cause explains several open or closed reports.
3. Pass on what a fix has to keep, learned from two failed attempts, so nobody repeats them.
4. Show that a fix is possible without visible change, and say plainly what it does not fix.

**Ask (one sentence at the end of the comment), for example:**
- "If this direction looks right to you, I'm happy to describe the approach in more detail or test a fix on the cases below."
- Optional: "#7610 was closed as a duplicate of this; the same cause applies."

**Method and scope disclosure (required, near the top). Facts to put in your own words:**
- The analysis and tests were done with Claude Opus 5.5; every number comes from runs you started and checked.
- The scope follows what you suspected and could check: you verified the Thai results yourself as a native reader.
- The other scripts (Devanagari, Bengali, Khmer, Lao, Arabic, Persian, Urdu, Latin with combining marks) are included as test samples. You cannot judge them as a reader. Ask for, and welcome, review by people who know those scripts.
- You tried a fix locally (AI-assisted). You do not post the code (CONTRIBUTING.md); section 5 describes in prose what a fix has to keep, and section 6 shows that those constraints can be met. Maintainers fix it their own way.

## 1. Suggested shape

1. **Opening paragraph (TL;DR, always visible):** cause + code link + one example. Material in section 2.
2. **Method and scope disclosure + ask.**
3. **Everything else in collapsible blocks**, so the comment stays short:
   ```
   <details><summary>Proof: content stream before/after</summary> … </details>
   <details><summary>Reports this explains</summary> … </details>
   <details><summary>What a fix has to keep</summary> … </details>
   <details><summary>Test results and limits</summary> … </details>
   ```

## 2. TL;DR material

- Typst splits a shaped run into `TextItem`s whenever a glyph's `y_offset` changes ([shaping.rs L348–359](https://github.com/typst/typst/blob/695ff9bbe3b5f24a28e57d147338c1cfc6f967b2/crates/typst-layout/src/inline/shaping.rs#L348-L359)).
- A mark that GPOS raises (a Thai tone mark, a Devanagari or Bengali vowel sign, U+030D, Arabic tanween) has a different `y_offset` from its base, so it ends up in a separate item.
- The PDF export passes each item to krilla separately. The mark therefore lands outside the cluster's `/ActualText` span, and krilla gives it the whole cluster text.
- Readers that honor the span (Chrome, poppler, MuPDF) read the cluster twice.
- Example (Sarabun, pdftotext): `กซึ่งก` → `กซึ่ซึ่งก`.

## 3. Proof (krilla#411 megacare-dev's line, Sarabun, Typst main 695ff9bbe)

Content stream of `กซึ่งก`, from `evidence/typst-4225/cases/411-megacare-sarabun-main.pdf`:

```
main                                   with the cluster kept in one item
BT                                     BT
  Tj [1]                ก                Tj [1]
  BDC /ActualText (ซึ่)                    BDC /ActualText (ซึ่)
    TJ [2, 3]           ซ ◌ึ                 TJ [2, 3]
  EMC                                      TJ [4]          ◌่ (inside the span)
ET                                       EMC
BT
  TJ [4]   ◌่  (own text item, outside the span)
ET
ToUnicode 4 → ซึ่                         ToUnicode 4 → (none)
```

pdftotext on main: `กซึ่ซึ่งก กขึ้ขึ้นก กสิ่สิ่งก กครั้รั้งก`.

## 4. Reports this explains (all reproduced on main 695ff9bbe)

| Report | Text | main | cluster kept in one item |
|---|---|---|---|
| #7610 (closed as dup), Noto Sans Thai | ไนท์…ขั้นตอน | poppler, MuPDF: doubled | poppler, MuPDF: exact |
| krilla#411 megacare-dev, Sarabun | กซึ่งก กขึ้นก … | poppler: `กซึ่ซึ่งก …` | poppler, MuPDF: exact |
| #8767 jeanm, default font | Niculi̍n sü̍bitu | poppler: `Niculi̍i̍n sü̍ü̍bitu` | MuPDF: exact; poppler: `Niculi̍n sü̍ bitu` |
| #8767 DIN 91379 (6 lines) | A̋ C̀ … | poppler 0/6, MuPDF 0/6 lines | poppler 6/6, MuPDF 6/6 |
| this issue, EdgeGreg, Noto Sans Bengali, UA-1 | শিক্ষার্থীর নাম | `শিক্ষার্থীর্থীর নাম` | MuPDF, PDFium: exact; poppler: `শিক্ষার্থী র নাম` |
| this issue, OP, Noto Sans Devanagari (Siddhanta is not free) | 2 Vedic lines | poppler 0/2, MuPDF 1/2 | poppler 1/2, MuPDF 2/2 |
| Typst's own test `text-copy-paste-ligatures` | مرحبًا | `مرحًبًبا` | `مرحًبا` |
| Typst's own test `math-accent-show-rule-3` | x̀ | `x̀x̀` | `x̀` |

Book scale: a 496-page Thai book in Sarabun has 21.7% of Thai words wrong in poppler, 36.3% in MuPDF and 7.4% in Chrome. With the cluster kept in one item, all three are 0%.

## 5. What a fix has to keep (found by testing)

- **Superscripts and subscripts must stay separate items.** Underline and highlight follow the item's position. A first attempt put the whole run in one item: synthesized superscripts rendered as subscripts, decorations followed the wrong baseline, and 19 tests failed.
- **Sign:** `Glyph::y_offset` is Y-up (typst-render uses `-y_offset`, the SVG export flips). The relative offset of a glyph inside an item must keep that sign.
- **Size:** shaping offsets, including the synthesized `script_shift`, are relative to the context size, while backends scale glyph metrics by the item's glyph size.
- **Which glyph's offset positions the item:** use the cluster's base (the first glyph with an advance), not its first glyph. In right-to-left text HarfBuzz returns a cluster in visual order, so its first glyph is often a zero-width dot or mark with an offset. A second attempt keyed on that glyph and moved the run off the baseline for extraction: MuPDF then moved the word to the end of the line (Scheherazade New: `إلى «صحيفة» مفرد نسبة`). The rendered output is the same either way.

## 6. Results of a local implementation (items split only at cluster boundaries, keyed on the base glyph)

Evidence that the constraints in section 5 can be met. Describe the result, not the code; if a maintainer asks how, answer in prose with section 5.

- typst-tests: 3891 passed and 8 mismatched.
  - PNG references are unchanged.
  - The 8 differ only by PDF/SVG hash; rendered at 300 dpi the PDFs are identical.
  - Two pdftags references each lose 2 MCIDs, because there are fewer text runs.
  - The 8 tests: columns-rtl, math-accent-show-rule-2/3, par-hanging-indent-rtl, quote-dir-align, quote-dir-author-pos, par-first-line-indent, text-copy-paste-ligatures.
- Rendering compared on 17 reporter cases, 12 script corpora and 3 Thai books (1,231 pages):
  - PDF: 0 pixel difference;
  - PNG: max 1/255;
  - SVG: max 17/255 (antialiasing).
- veraPDF passes the PDF/UA-1 and PDF/A-2a outputs.
- Compile time is unchanged, and the PDF is 9% smaller (fewer text objects).

## 7. Limits (state them)

- **Readers that use only ToUnicode (pypdf, pdfminer; also Preview, and Firefox up to pdf.js 6.5.438; pdf.js master reads /ActualText since #22686, 2026-12-05).**
  - With the mark inside the span, krilla gives it no ToUnicode entry, so these readers read an unmapped code (`\x07`, `(cid:7)`) instead of a duplicate. Both are wrong.
  - That part is krilla's (krilla#411).
  - With a per-glyph ToUnicode on top, the Thai cases are exact in every reader tested except PDFium with Noto Sans Thai.
- **Right-to-left order.** Arabic, Persian and Urdu are still wrong in most readers. That is a separate problem (krilla#501, poppler#1798, and haazeem's comment in this issue).
  - Nastaliq: no reader is exact before or after, and MuPDF gets worse (character error 0.33→0.73).
  - Naskh: PDFium goes from 0.20 to 0.40 on one label.
- **poppler inserts a space** before some mark-bearing clusters (`sü̍ bitu`, `শিক্ষার্থী র`). This is probably the span-box placement described in krilla#501; not verified.

## 8. Links

- Harness: https://github.com/phoneee/pdf-thai-copy-eval. Link `evidence/VERIFICATION.md` (every check) and `evidence/typst-4225/` (`reporter_cases.py`, the `.typ` cases and `results.json`) so readers can see how it was tested and rerun it.
- @mentions: none needed. LaurenzV follows the issue. Mentioning EdgeGreg or jeanm would notify them.
