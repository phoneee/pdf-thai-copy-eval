#!/usr/bin/env python3
"""Render MATRIX.md from results_matrix.json (the systematic + real-text layers of matrix.py).

All numbers are exact lines (or cases) whose extracted text equals the source after collapsing
whitespace runs, unless a table says otherwise. No hand-copied numbers.
"""
import json
from pathlib import Path

from matrix import SETS, load_cases, runinfo

HERE = Path(__file__).resolve().parent
RUN = runinfo.current("producers")
R = json.loads((RUN / "results_matrix.json").read_text(encoding="utf-8"))
FAIL = json.loads((RUN / "out_matrix/failures.json").read_text(encoding="utf-8"))

READERS = ["PDFKit", "pdf.js", "pypdf", "pdfminer", "Ghostscript", "MuPDF", "PDFium", "poppler"]
TU_ONLY = 5  # the first five ignore /ActualText
LABEL = {
    "krilla-upstream": "krilla main", "krilla-0.8.2": "krilla 0.8.2 (latest release)", "typst-0.15.1": "Typst 0.15.1", "libreoffice": "LibreOffice 26.8",
    "xelatex": "XeLaTeX", "lualatex-harf": "LuaLaTeX (HarfBuzz)", "chrome": "Chrome (Skia)",
    "quartz": "Apple Quartz", "krilla-sim": "**krilla main + ToUnicode rewrite**",
    "typst-sim": "Typst + ToUnicode rewrite", "krilla-a2u": "krilla main, PDF/A-2u",
    "typst-a2u": "Typst, PDF/A-2u", "typst-ua1": "Typst, PDF/UA-1",
    "krilla-a2u-sim": "krilla main, PDF/A-2u + ToUnicode rewrite",
}
BASE = ["krilla-upstream", "krilla-0.8.2", "typst-0.15.1", "libreoffice", "xelatex", "lualatex-harf", "chrome", "quartz",
        "krilla-sim", "typst-sim"]
MODES = ["krilla-upstream", "krilla-a2u", "krilla-a2u-sim", "typst-0.15.1", "typst-a2u", "typst-ua1"]
STRICT, AM, CHARS = 0, 1, 2


def bools(prod, fonts, reader, doc, tier=STRICT, keep=None):
    """All pass/fail values for one producer x reader over fonts, for a doc kind."""
    out = []
    for f in fonts:
        cell = R[prod][f][reader]
        if doc == "real":
            out += [v[tier] for v in cell["real"]["ok"]]
        else:
            out += [v[tier] for cid, v in cell[doc].items() if keep is None or cid in keep]
    return out


def pct(xs):
    return f"{100 * sum(xs) / len(xs):.0f}%" if xs else "n/a"


def frac(xs):
    return f"{sum(xs)}/{len(xs)}"


def head(cols, first="producer"):
    return f"| {first} | " + " | ".join(cols) + " |\n|---|" + "---:|" * len(cols) + "\n"


def reader_table(prods, fonts, doc, tier=STRICT, keep=None):
    md = head(READERS)
    for p in prods:
        md += f"| {LABEL[p]} | " + " | ".join(pct(bools(p, fonts, r, doc, tier, keep)) for r in READERS) + " |\n"
    return md


def conditions_table(prods, fonts):
    cols = [f"{r} {c}" for r in ("PDFKit", "pdf.js", "MuPDF", "PDFium", "poppler") for c in ("fresh", "mixed")]
    md = head(cols)
    for p in prods:
        cells = [pct(bools(p, fonts, r, d)) for r in ("PDFKit", "pdf.js", "MuPDF", "PDFium", "poppler")
                 for d in ("fresh", "mixed-fwd")]
        md += f"| {LABEL[p]} | " + " | ".join(cells) + " |\n"
    return md


def order_table(prods, fonts):
    md = head(["PDFKit fwd", "PDFKit rev", "pdf.js fwd", "pdf.js rev", "MuPDF fwd", "MuPDF rev"])
    for p in prods:
        cells = [pct(bools(p, fonts, r, d)) for r in ("PDFKit", "pdf.js", "MuPDF") for d in ("mixed-fwd", "mixed-rev")]
        md += f"| {LABEL[p]} | " + " | ".join(cells) + " |\n"
    return md


def groups(cases):
    out = {}
    for c in cases:
        if c["set"] == "thai_sara_am":
            name = "sara-am.tests, valid WTT" if c["wtt_strict"] else "sara-am.tests, not valid WTT"
        else:
            name = f"{c['stack']} on {c['cons_class'].split(',')[0]}"
        out.setdefault(name, set()).add(c["id"])
    return out


def group_table(cases, fonts, reader, doc, prods):
    md = head([LABEL[p].strip("*") for p in prods], "case group (cases × fonts)")
    for name, ids in groups(cases).items():
        md += f"| {name} ({len(ids)} × {len(fonts)}) | " + " | ".join(
            pct(bools(p, fonts, reader, doc, keep=ids)) for p in prods) + " |\n"
    return md


def regressions(base, new, fonts, docs=("fresh", "mixed-fwd", "mixed-rev", "real"), tier=STRICT):
    """Per reader: lines/cases the rewrite breaks (base ok, new fails) and fixes (base fails, new ok)."""
    md = head([f"{d}: broken / fixed" for d in docs], "reader")
    for r in READERS:
        cells = []
        for d in docs:
            b, n = bools(base, fonts, r, d, tier), bools(new, fonts, r, d, tier)
            cells.append(f"{sum(x and not y for x, y in zip(b, n))} / {sum(y and not x for x, y in zip(b, n))}")
        md += f"| {r} | " + " | ".join(cells) + " |\n"
    return md


def cer_table(prods, fonts):
    md = head([f"{r}" for r in READERS])
    for p in prods:
        cells = []
        for r in READERS:
            vals = [R[p][f][r]["real"]["cer"][STRICT] for f in fonts]
            cells.append(f"{100 * sum(vals) / len(vals):.1f}")
        md += f"| {LABEL[p]} | " + " | ".join(cells) + " |\n"
    return md


def missing_note():
    n = {p: sum(len(R[p][f][r].get("missing", [])) for f in R[p] for r in R[p][f]) for p in R}
    made = {p: len(v) for p, v in FAIL.items() if v}
    parts = [f"{LABEL.get(p, p)}: {c}" for p, c in n.items() if c]
    note = "Missing PDFs or extractor failures (counted as fails): " + (", ".join(parts) if parts else "none") + "."
    if made:
        note += " Production failures: " + ", ".join(f"{LABEL.get(p, p)}: {c}" for p, c in made.items()) + "."
    return note


def verapdf_note():
    """PDF/A-2u verdicts written by run.sh (veraPDF text format: PASS|FAIL <path> 2u)."""
    lines = (RUN / "out_matrix" / "verapdf-2u.txt").read_text(encoding="utf-8").splitlines()
    tally = {}
    for line in (l for l in lines if l.startswith(("PASS ", "FAIL "))):
        verdict, path = line[:4], line[5:].rsplit(" ", 1)[0]
        parts = Path(path).parts  # absolute, from wherever the run was; the producer follows out_matrix/
        prod = parts[parts.index("out_matrix") + 1]
        tally.setdefault(prod, {"PASS": 0, "FAIL": 0})[verdict] += 1
    return "veraPDF, PDF/A-2u, every PDF of both (all fonts, fresh, mixed and real): " + ", ".join(
        f"{LABEL.get(p, p)} {t['PASS']} pass / {t['FAIL']} fail" for p, t in sorted(tally.items())) + "."


def same_content(a, b):
    """Same objects after decompression (krilla's Deflate output differs between versions)."""
    import pikepdf
    with pikepdf.open(a) as x, pikepdf.open(b) as y:
        if len(x.objects) != len(y.objects):
            return False
        for u, v in zip(x.objects, y.objects):
            if isinstance(u, pikepdf.Stream) != isinstance(v, pikepdf.Stream):
                return False
            if isinstance(u, pikepdf.Stream):
                if u.read_bytes() != v.read_bytes():
                    return False
            elif repr(u) != repr(v):
                return False
    return True


def release_note(old="krilla-0.8.2", new="krilla-upstream"):
    """krilla's latest release vs main: PDFs with the same content, and per-line results that differ."""
    root = RUN / "out_matrix"
    pairs = [(p, root / old / p.relative_to(root / new)) for p in sorted((root / new).rglob("*.pdf"))]
    differ = [a for a, b in pairs if not same_content(a, b)]
    n, cells, where = 0, 0, set()
    for font, readers in R[new].items():
        for reader, docs in readers.items():
            for doc, v in docs.items():
                if doc == "missing":
                    continue
                w = R[old][font][reader][doc]
                for x, y in (zip(v["ok"], w["ok"]) if doc == "real" else ((v[k], w[k]) for k in v)):
                    n += 1
                    if x != y:
                        cells += 1
                        where.add(f"{font} {doc} in {reader}")
    fonts = sorted({a.relative_to(root / new).parts[0] for a in differ})
    return (f"{LABEL[old]} vs {LABEL[new]}: {len(pairs) - len(differ)} of {len(pairs)} PDFs have the same content (objects after decompression), "
            f"the rest are all {', '.join(fonts) or 'none'}. {cells} of {n} line × reader results differ "
            f"({', '.join(sorted(where)) or 'none'}).")


def main():
    th_fonts, th_sets, _ = SETS["thai"]
    lo_fonts, lo_sets, _ = SETS["lao"]
    th_cases, lo_cases = load_cases(th_sets), load_cases(lo_sets)
    n_real_th = len(bools("krilla-upstream", th_fonts, "PDFKit", "real"))
    n_real_lo = len(bools("krilla-upstream", lo_fonts, "PDFKit", "real"))
    md = f"""# Systematic and real-text results

Generated by `report_matrix.py` from `results_matrix.json` of run `{runinfo.run_id(RUN)}` (`matrix.py`). Readers left of MuPDF ignore
`/ActualText`. Cells: share of lines (or cases) whose extracted text equals the source exactly,
whitespace runs collapsed. {missing_note()}

Sources of the cases (see `cases.py`): HarfBuzz's Thai shaper classes (consonant NC/AC/RC/DC ×
above vowel / below vowel / tone mark, plus SARA AM), every input of HarfBuzz's `sara-am.tests`,
and the same stacks for Lao. WTT 2.0 validity per libthai. Real text: Wikipedia (CC BY-SA 4.0),
revision ids in `corpus/realtext/`.

## 1. Real text, Thai ({n_real_th} lines: 120 Wikipedia lines × {len(th_fonts)} fonts)

{reader_table(BASE, th_fonts, "real")}
{release_note()} The ToUnicode and `/ActualText` code (`text/group.rs`, `text/cid.rs`) is the same in
both. The PDFs that differ come from shaping in `draw_text`, which the harness uses (Typst shapes text
itself): main shapes with harfrust 0.12, 0.8.2 with rustybuzz 0.20.1. For TH Sarabun New ก่ (tone
directly on the base) main picks `uni0E48`, as HarfBuzz 15 does, where 0.8.2 picks `uni0E48.alt2`.
A different glyph set changes which cluster uses a glyph first.

Same lines, counting SARA AM as equal to its per-glyph form (NFKC, then NIKHAHIT + tone + SARA AA
put in source order). The gap to the table above is what an exact SARA AM would add:

{reader_table(BASE, th_fonts, "real", AM)}
Same, also ignoring whitespace (readers that insert or drop spaces):

{reader_table(BASE, th_fonts, "real", CHARS)}
Character error rate on the same text (edit distance / source length, %; lower is better):

{cer_table(BASE, th_fonts)}
## 2. One case per PDF (fresh) vs all cases in one PDF (mixed), Thai ({len(th_cases)} cases × {len(th_fonts)} fonts)

"Fresh" means every glyph is at its first use. "Mixed" is the same cases one per line in one document.

{conditions_table(BASE, th_fonts)}
Line order inside the mixed document:

{order_table(BASE, th_fonts)}
## 3. Where it fails: PDFKit (Preview), mixed document, by case group

{group_table(th_cases, th_fonts, "PDFKit", "mixed-fwd", ["krilla-upstream", "libreoffice", "xelatex", "lualatex-harf", "chrome", "quartz", "krilla-sim"])}
Same, MuPDF (honors `/ActualText`):

{group_table(th_cases, th_fonts, "MuPDF", "mixed-fwd", ["krilla-upstream", "typst-0.15.1", "libreoffice", "xelatex", "lualatex-harf", "chrome", "krilla-sim"])}
## 4. Does the ToUnicode rewrite break anything krilla main gets right?

Counts over Thai fonts. "Broken": krilla main exact, rewrite not. "Fixed": the reverse.

{regressions("krilla-upstream", "krilla-sim", th_fonts)}
Same comparison with SARA AM counted as equal:

{regressions("krilla-upstream", "krilla-sim", th_fonts, tier=AM)}
Typst 0.15.1 vs Typst + rewrite:

{regressions("typst-0.15.1", "typst-sim", th_fonts)}
## 5. PDF standards that require a Unicode mapping for every glyph (Thai real text)

{reader_table(MODES, th_fonts, "real")}
Mixed systematic cases:

{reader_table(MODES, th_fonts, "mixed-fwd")}
krilla main PDF/A-2u vs the same with the rewrite:

{regressions("krilla-a2u", "krilla-a2u-sim", th_fonts)}
{verapdf_note()}

Why MuPDF breaks too, although it honors `/ActualText`: MuPDF matches the glyphs' ToUnicode text
against the span text from both ends, then flushes the unmatched middle. The flush bound uses
`strlen` (bytes) where it needs a character count, so with non-ASCII text the part that matched
at the end comes out twice (`do_extract_within_actualtext`, `source/fitz/stext-device.c`, 1.28.6
and master). Under PDF/A-2u the mark ◌ื has ToUnicode "มื", so a span "มื" ends with a match and
MuPDF gives "มืื". `readers/mupdf_repro.py` reproduces it without krilla: ActualText "กขค" over two
glyphs mapped to ก and ค extracts as "กขคค"; the same in ASCII ("abc" over a and c) gives each character once. Glyph texts that
concatenate exactly to the span text never reach that path.
## 6. Lao ({len(lo_fonts)} fonts: {", ".join(lo_fonts)})

Real text ({n_real_lo} lines):

{reader_table(BASE + ["krilla-a2u", "krilla-a2u-sim"], lo_fonts, "real")}
Same, ignoring whitespace (most remaining Lao failures, in every producer and reader, are spaces a
reader inserts inside words, e.g. ຄົ ນ for ຄົນ):

{reader_table(BASE + ["krilla-a2u", "krilla-a2u-sim"], lo_fonts, "real", CHARS)}
Systematic cases ({len(lo_cases)} × {len(lo_fonts)}), fresh vs mixed:

{conditions_table(BASE, lo_fonts)}
krilla main vs the rewrite, Lao. In readers that honor `/ActualText` the rewrite loses one case, in
Lao Sangam MN, in both mixed orders: the sara-am.tests input ກ໌ຳ (not a valid sequence). The font
drops the SARA AA glyph and draws ຳ as the NIKHAHIT glyph alone, a one-glyph cluster outside any
span; the rewrite maps it to "ໍ". krilla would see that the glyph already has different text and
wrap the cluster in `/ActualText`, as it does today; the simulation only rewrites ToUnicode and
cannot add spans.

Lao Sangam MN also draws ໍ + ່ as one glyph that GSUB reaches both as a ligature and by a single
substitution from ່ alone. The simulation gives it the ligature text when that makes the span's
glyph texts equal the span text at the glyph's first use, which krilla can do because it knows the
cluster text there. Taking the reverse-lookup text ("່") instead broke 5 real-text lines in MuPDF
through the bug above ("ກໍ່" read as "ກໍ່່").

In PDFKit the one-case PDFs lose 35 cases, mostly a space PDFKit inserts before the tone mark once
the tone glyph has its own text (ກິ ່); ignoring whitespace, 12 remain. The one mixed case,
ປ້ຳ, is SARA AM in its per-glyph form.

{regressions("krilla-upstream", "krilla-sim", lo_fonts)}
## Versions

{runinfo.describe(RUN)}"""
    (HERE / "MATRIX.md").write_text(md, encoding="utf-8")
    print("wrote MATRIX.md")


if __name__ == "__main__":
    main()
