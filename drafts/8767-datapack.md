# Data pack for a short comment on typst/typst#8767

Raw material. Write the comment in your own words (Typst CONTRIBUTING.md). Post it **after** your #4225 comment, so you can link it.

## 0. Intent and ask

**Why post:** the OP describes two mappings as one bug. They have different causes in different projects, and fixing only one will not make DIN 91379 text extract correctly. The comment should:
1. Split the report into its two causes and say where each one belongs.
2. Point to #4225 for the Typst part instead of repeating the analysis.
3. Prevent this issue from being closed when only the Typst part is fixed.

**Ask (one sentence), for example:** "Could this stay open, or be linked to krilla#411, until both parts are fixed?"

**Method and scope disclosure (short, same facts as #4225):** tested with Claude Opus 5.5; you checked Thai yourself; the Latin DIN 91379 and Monégasque results are machine-compared against the source text, and you welcome review by people who use these characters.

**Length:** 5–10 lines + one small table. All details are in #4225.

## 1. The two causes (from the OP's own description)

The OP (vk-github18) wrote: "maps the glyphs of the accents to the sequence of base letter and accents instead of just the accent. Additionally the base letter is mapped to base letter plus accent instead of just the base letter."

1. **Accent glyph → base + accent (the doubling).** Typst's part, the same cause as #4225. GPOS raises the accent, so it goes into its own `TextItem`, outside the cluster's `/ActualText` span, and krilla gives it the whole cluster text. jeanm's `Niculi̍n` → `Niculi̍i̍n` is the same thing.
2. **Base letter → base + accent.** krilla's part: the first glyph of a cluster carries the whole cluster text, with no entry for the other glyphs. That is krilla#411. Nothing in Typst changes it.

## 2. Measured (Typst main 695ff9bbe, default font, `studies/typst-4225/runs/<id>/cases/8767-*`)

Exact lines, main → with the cluster kept in one text item (Typst part only):

| Text | poppler | poppler -raw | MuPDF | Chrome (PDFium) | Preview, pypdf |
|---|---|---|---|---|---|
| DIN 91379 sequences (OP's file, 6 lines) | 0 → 6 | 0 → 3 | 0 → 6 | 0 → 1 | 0 → 0 |
| `Niculi̍n sü̍bitu` (jeanm) | 0 → 0 (`sü̍ bitu`, extra space) | 0 → 1 | 0 → 1 | 0 → 0 | Preview 0 → 1, pypdf 0 → 0 |

- Character error rate for the DIN file: poppler 0.52→0.00, MuPDF 0.73→0.00, PDFium 0.57→0.07, Preview 0.66→0.22.
- pypdf after the Typst change: `Niculi̍\x07n sü̍\x07bitu`. The doubled accent is gone, but the accent has no ToUnicode entry. That is cause 2 (krilla).
- `-raw`: Sovichea recommends `pdftotext -raw`. With the Typst change, plain pdftotext gets the DIN file fully right and `-raw` gets 3/6. So which poppler mode you use matters when you compare results.

## 3. Relation to Sovichea's comment

- Sovichea reports (2026-08-25) that a modified Typst + krilla ("Typsastra Enhanced Unicode Engine") makes the DIN 91379 sequences round-trip in several extraction libraries, and suspects the fix belongs in krilla.
- Our measurements fit that, with one refinement: the doubling comes from Typst splitting the cluster (cause 1), and krilla's ToUnicode is cause 2. A full fix needs both, which a build that modifies both would show.
- Say this as agreement plus a clarification, not as a correction.

## 4. Links

- Your #4225 comment (once posted)
- Harness cases: https://github.com/phoneee/pdf-thai-copy-eval/tree/main/studies/typst-4225 (latest run, `cases/8767-*`)
- krilla#411
- @mentions: none needed. Quoting the OP's sentence notifies nobody. A bare `@Sovichea` or `@jeanm` would notify them.
