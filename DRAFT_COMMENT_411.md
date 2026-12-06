I re-ran every case posted in this thread against current krilla main (`b34af92`, 4 Dec), and answered the LibreOffice/LaTeX question. Summary first, details below.

| Posted by | Case | Result |
|---|---|---|
| issue report | ตำ after a standalone า copies as ตำา in Preview/Firefox | **Reproduced** on current main in 5 fonts, glyf and CFF |
| @LaurenzV | How do LibreOffice and LaTeX handle it, and do they modify the font? | **Answered**: neither modifies the font. LibreOffice has the same problem; XeTeX avoids most of it with a different ToUnicode policy |
| @megacare-dev | Typst doubles part of a syllable in `pdftotext` | **Reproduced** exactly. The cause is in Typst (typst/typst#4225), not krilla's ToUnicode |
| @khaledhosny | Type3 glyphs for mappings ToUnicode can't express | **Not tested** |

Harness, scripts and results: https://github.com/phoneee/pdf-thai-copy-eval (illustrated report with screenshots and the test PDFs: https://phoneee.github.io/pdf-thai-copy-eval/studies/producers/page/; section 0 covers this thread). The key results are also here.

### 1. The issue's own example, on current main

<!-- drag studies/producers/page/github/thread-issue.png here -->

Line 2 (ต + ำ, after สา on line 1), copied:

| | Preview | Firefox (pdf.js 6.5.438) | Chrome (PDFium) | poppler | MuPDF |
|---|---|---|---|---|---|
| krilla main, all 5 fonts | ตำา ✗ | ตำ + U+0004 + า ✗ | ตำ ✓ | ตำ ✓ | ตำ ✓ |
| krilla main + ToUnicode rewrite | ตํา (◌ํ + า) | ตํา (◌ํ + า) | ตำ ✓ | ตำ ✓ | ตำ ✓ |
| my fork, glyf fonts | ต + U+2060 + ำ ✗ | ตำ ✓ | ต + U+2060 + ำ ✗ | ต + U+2060 + ำ ✗ | ต + U+2060 + ำ ✗ |
| my fork, span kept, glyf fonts | ต + U+2060 + ำ ✗ | ตำ ✓ | ตำ ✓ | ตำ ✓ | ตำ ✓ |
| my fork, Kinnari (CFF) | ตำา ✗ | ตำ + U+0004 + า ✗ | ตำ ✓ | ตำ ✓ | ตำ ✓ |

A correction to my original post: the fork does not copy ตำ cleanly in Preview. It inserts U+2060 WORD JOINER, and it broke the readers that krilla main gets right because it dropped the `/ActualText` span on those clusters. Keeping the span fixes Chrome, poppler and MuPDF (third row; on a 23-line Thai corpus it is equal to or better than the fork in every reader), but Preview still gets the joiner, so I'm still not proposing alias CIDs. The span-kept version, rebased on current main as two commits (per-glyph ToUnicode, then alias CIDs), is on [phoneee/krilla `complex-script-copy`](https://github.com/phoneee/krilla/compare/main...phoneee:krilla:complex-script-copy) for reference; the first commit alone is the ToUnicode-policy change I'd suggest.

Fonts: Noto Serif Thai, Kinnari, Niramit, Sarabun, Noto Sans Thai. Current main writes the same content, font and ToUnicode streams as `67b44f7` for all 10 corpus fonts (only object order differs), so the earlier measurements still hold.

### 2. LibreOffice and LaTeX

I matched every embedded glyph outline against the original fonts. LibreOffice 26.8, XeLaTeX, LuaLaTeX, Chrome (Skia) and Apple Quartz emit 0 glyphs under a second code. They differ only in ToUnicode:

- **LibreOffice 26.8** does what krilla does. The first glyph of a cluster gets the cluster text, the first use wins, and `/ActualText` covers the cluster. For Niramit both write identical entries, so readers that ignore `/ActualText` get the same wrong text from both.
- **XeTeX (xdvipdfmx)** maps each glyph to its own character (reverse cmap, then reverse GSUB) and writes no `/ActualText`.

To test whether the policy alone explains the difference, I rewrote only the ToUnicode entries of glyphs krilla already wraps in `/ActualText`, xdvipdfmx-style. Fonts, content streams and spans are untouched. On Thai Wikipedia (120 lines × 5 fonts), lines copied exactly:

| | Preview | Firefox | MuPDF | PDFium | poppler |
|---|---:|---:|---:|---:|---:|
| krilla main | 1% | 0% | 100% | 91% | 91% |
| LibreOffice 26.8 | 1% | 0% | 90% | 91% | 92% |
| XeLaTeX | 70% | 76% | 44% | 66% | 60% |
| **krilla main + rewrite** | **74%** | **76%** | 100% | 91% | 91% |

98% / 100% in Preview / Firefox if SARA AM counts as equal to ◌ํ + า. The rewrite breaks 1 of 2,190 lines that main gets right (a canonically equivalent reorder in Kinnari) and changes nothing in MuPDF, PDFium or poppler.

In everyday sentences (9 lines in Sarabun, copied in the real apps), the rewrite takes Preview from 0/9 to 7/9 and the pdf.js viewer from 0/9 to 8/9. Many of krilla main's errors are other real words: ป่า (forest) → ป้า (aunt), ไม่ (not) → ไม้ (wood), น้ำ (water) → นา (rice field).

A note on Firefox: pdf.js merged `/ActualText` support into master on 5 Dec (mozilla/pdf.js#22686, closing #12237). All Firefox numbers here are from the latest release, 6.5.438, which reads only ToUnicode. Once that ships, Firefox should behave like Chrome for spanned text, and the ToUnicode policy matters mainly for Preview, pypdf/pdfminer and older Firefox versions.

<!-- optional: drag studies/producers/page/github/demo-apps.png here -->

### 3. @megacare-dev's doubling: it's Typst

Your source, with your line and the Sarabun words you named, run through Typst 0.15.1 and through krilla main directly (same font, same text). `pdftotext`:

| | Niramit | Sarabun |
|---|---|---|
| Typst 0.15.1 | กซึ่ซึ่ งก กขึ้ขึ้นก กสิ่สิ่ งก กครั้งก | กซึ่ซึ่งก กขึ้ขึ้นก กสิ่สิ่งก กครั้รั้งก / กั้กั้น ครั้รั้ง |
| Typst 0.15.1, PDF/UA-1 | same | same |
| krilla main | กซึ่ งก กขึ้นก กสิ่งก กครั้งก | กซึ่งก กขึ้นก กสิ่งก กครั้งก / กั้น ครั้ง |

Everything you reported reproduces, including Noto Sans Thai being worse. IBM Plex Sans Thai Looped (the cut I had installed) doubles as well. krilla main never doubles in poppler or MuPDF. With the rewrite it is exact in Preview and Firefox for all four fonts.

The cause is visible in the content stream:

<!-- drag studies/producers/page/github/thread-typst-ops.png here -->

```
Typst 0.15.1                           krilla main
BT                                     BT
  Tj <1>                ก                Tj <1>                ก
  BDC /ActualText (ซึ่)                    BDC /ActualText (ซึ่)
    TJ <2> <3>          ซ ◌ึ                 TJ <2> <3>          ซ ◌ึ
  EMC                                      TJ <4>              ◌่
ET                                       EMC
BT                                     ET
  TJ <4>   ◌่  (outside the span)
ET
ToUnicode: 4 → ซึ่                      ToUnicode: 4 → (none)
```

Typst passes the tone mark to krilla in a separate draw call, so the mark lands outside the `/ActualText` span. krilla then treats it as the first glyph of a cluster and gives it the whole cluster text. Readers that honor the span read ซึ่ from the span and ซึ่ again from the mark. Typst splits a run into text items wherever a glyph's vertical offset changes, and a mark that GPOS raises has a different offset than its base. I described this with measurements on typst/typst#4225 (it also explains #7610 and #8767).

The two halves are independent. I kept Typst's cluster in one text item locally to check, then applied the ToUnicode rewrite on top. Lines copied exactly, out of 2:

| Typst main 695ff9bbe | Preview | Firefox | Chrome | poppler | MuPDF | pypdf |
|---|---|---|---|---|---|---|
| as is, Sarabun | 0 | 0 | 0 | 0 | 0 | 0 |
| + rewrite | 2 | 0 | 0 | 0 | 0 | 2 |
| + cluster in one item | 1 | 0 | 2 | 2 | 2 | 0 |
| + both | **2** | **2** | **2** | **2** | **2** | **2** |

Niramit is the same with both changes. Noto Sans Thai is too, except Chrome (0/2, a PDFium cluster split that happens without Typst too). With only the Typst change, readers that use only ToUnicode get an unmapped code where the duplicate was, because krilla gives the mark no entry. That part is this issue.

### 4. @khaledhosny's Type3 idea

Not tested. In this data, one ToUnicode entry per glyph can't express only a few things: SARA AM (its SARA AA glyph is the same glyph as า), glyphs that GSUB reaches two ways (one Lao font), and reordering scripts. A Type3 wrapper could give SARA AM its second code without changing the font program. I can't say more without trying it.

### What I'd suggest

The change with the most effect and no font modification is the ToUnicode policy: one character per glyph for glyphs inside `/ActualText`, while keeping the spans. An exact SARA AM is the only place the font-modification question comes up, and it could be decided separately. I know you'd rather do this yourself, so take this as input. I can turn these cases into krilla tests if that helps.

<sub>Investigated and tested with Claude Opus 5.5, within the scope I suspected. I checked the Thai results myself as a native reader; the Lao, Devanagari, Khmer and other cases are included as test samples, and I'd welcome review from people who read those scripts. The code on the fork was written with the same help. Every number comes from my own runs (`thread_cases.py` for this comment).</sub>
