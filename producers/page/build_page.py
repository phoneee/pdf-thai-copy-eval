#!/usr/bin/env python3
"""Build page/index.html (the illustrated results page) from results.json + analysis.json and the
PDFs of the latest producers run. Line crops are rendered with MuPDF into page/figures/; the app
screenshots from screenshots/capture.sh are copied there too, and the PDF they show is read glyph
by glyph (glyphs.py).

Usage: python producers/page/build_page.py   (after `make producers`)
"""
import difflib
import json
import shutil
import sys
from itertools import zip_longest
import unicodedata
from pathlib import Path

import pymupdf
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent  # producers/page
ROOT = HERE.parent  # producers
sys.path.insert(0, str(ROOT.parent / "lib"))
sys.path.insert(0, str(ROOT))
import runinfo  # noqa: E402
from paths import CORPUS  # noqa: E402
from produce import FONTS  # noqa: E402
from score import GROUPS, matrix  # noqa: E402
import report_matrix as M  # noqa: E402  (reads results_matrix.json)
import glyphs  # noqa: E402

RUN = runinfo.current("producers")
R = json.loads((RUN / "results.json").read_text(encoding="utf-8"))
A = json.loads((RUN / "analysis.json").read_text(encoding="utf-8"))

PRODUCERS = ["krilla-upstream", "krilla-0.8.2", "typst-0.15.1", "libreoffice", "chrome", "quartz", "xelatex",
             "xelatex-actualtext", "lualatex-node", "lualatex-harf", "krilla-fork", "krilla-sim", "typst-sim"]
PROPOSALS = {"krilla-fork", "krilla-sim", "typst-sim"}
TU_ONLY = ["PDFKit", "pdf.js", "pypdf", "pdfminer", "Ghostscript"]
AT_AWARE = ["MuPDF", "PDFium", "poppler"]
LABEL = {
    "krilla-upstream": "krilla main",
    "krilla-0.8.2": "krilla 0.8.2",
    "typst-0.15.1": "Typst 0.15.1",
    "libreoffice": "LibreOffice 26.8",
    "chrome": "Chrome (Skia)",
    "quartz": "Apple Quartz",
    "xelatex": "XeLaTeX",
    "xelatex-actualtext": "XeLaTeX + actualtext",
    "lualatex-node": "LuaLaTeX node",
    "lualatex-harf": "LuaLaTeX harf",
    "krilla-fork": "phoneee fork",
    "krilla-sim": "krilla + ToUnicode rewrite",
    "typst-sim": "Typst + ToUnicode rewrite",
}
READER_LABEL = {"PDFKit": "PDFKit (Preview)", "pdf.js": "pdf.js (Firefox)", "PDFium": "PDFium (Chrome)"}

SHOTS = ROOT / "screenshots"
SHOT_READERS = [("preview", "Preview", "PDFKit, ToUnicode only"), ("pdfjs", "pdf.js viewer", "ToUnicode only"),
                ("chrome", "Chrome", "PDFium, reads /ActualText")]
SHOT_PDFS = [("main", "krilla main"), ("rewrite", "krilla main + rewrite")]
SHOT_FONT = "Sarabun"  # capture.sh sets the demo in this font

SHOWCASE_FONT = "Niramit"
SHOWCASE_LINES = [5, 2]  # megacare's line on krilla#411, then sara am in running text
SHOWCASE_PRODUCERS = ["krilla-upstream", "libreoffice", "xelatex", "chrome", "quartz", "krilla-sim"]
SHOWCASE_READERS = ["PDFKit", "pdf.js", "PDFium"]

ZOOM = 3                 # render scale (216 dpi)
INK = 200                # gray level below which a pixel counts as ink
MERGE_GAP_PT = 6         # ink bands closer than this belong to one text line (stacked marks)
PAD_PT = 4


def ink_bands(pix):
    """Vertical ink extents (y0, y1) in pixels, one per text line."""
    w, data = pix.width, pix.samples
    lut = bytes(0 if v < INK else 255 for v in range(256))
    rows = [data[y * w:(y + 1) * w].translate(lut).rstrip(b"\xff") for y in range(pix.height)]
    bands, start, last = [], None, None
    for y, r in enumerate(rows):
        if not r:
            continue
        if start is None or y - last > MERGE_GAP_PT * ZOOM:
            if start is not None:
                bands.append((start, last))
            start = y
        last = y
    if start is not None:
        bands.append((start, last))
    return bands, rows


def crop_lines(producer, font, line_idx, n_lines):
    """Save one PNG per requested line; return {line: {src, w, h}} (w, h in pt). Lines may span pages."""
    doc = pymupdf.open(RUN / "out" / producer / f"{font}.pdf")
    found = []  # (page, y0, y1, right) in pixels
    for page in doc:
        pix = page.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), colorspace=pymupdf.csGRAY)
        bands, rows = ink_bands(pix)
        found += [(page, y0, y1, max(len(rows[y]) for y in range(y0, y1 + 1))) for y0, y1 in bands]
    if len(found) != n_lines:
        raise SystemExit(f"{producer}/{font}: found {len(found)} ink bands, expected {n_lines}")
    out, pad = {}, PAD_PT * ZOOM
    for i in line_idx:
        page, y0, y1, right = found[i]
        clip = pymupdf.Rect(40 - PAD_PT, (y0 - pad) / ZOOM, right / ZOOM + PAD_PT, (y1 + pad) / ZOOM)
        rel = f"figures/{producer}-{font}-L{i}.png"
        pix = page.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), clip=clip)
        pix.save(HERE / rel)
        out[i] = {"src": rel, "w": round(pix.width / ZOOM), "h": round(pix.height / ZOOM)}
    return out


def clusters(s):
    """Rough grapheme clusters: a base plus following marks (Mn/Mc/Me) and SARA AM."""
    out = []
    for ch in s:
        if out and (unicodedata.category(ch) in ("Mn", "Mc", "Me") or ch == "ำ"):
            out[-1] += ch
        else:
            out.append(ch)
    return out


def visible(s):
    """Show invisible / unrenderable code points (controls, format chars, PUA) as <U+XXXX>."""
    return "".join(f"\u27e8U+{ord(c):04X}\u27e9" if unicodedata.category(c) in ("Cc", "Cf", "Co", "Cn")
                   else c for c in s)


def code_points(s):
    return " ".join(f"U+{ord(c):04X}" for c in s)


def diff_segments(expected, got):
    """[[display text, is_wrong, code points], ...] over the extracted text, aligned on clusters.
    A missing source cluster becomes an empty wrong segment whose code points name what is missing."""
    e, g = clusters(expected), clusters(got)
    segs = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=e, b=g, autojunk=False).get_opcodes():
        text = "".join(g[j1:j2])
        if tag == "equal":
            segs.append([text, False, ""])
        elif tag == "delete":
            segs.append(["", True, "missing " + code_points("".join(e[i1:i2]))])
        else:
            segs.append([visible(text).replace(" ", "\u2423"), True,
                         f"{code_points(text)} (source: {code_points(''.join(e[i1:i2]))})"])
    return segs


def showcase():
    exp = FONTS[SHOWCASE_FONT].lines()
    crops = {p: crop_lines(p, SHOWCASE_FONT, SHOWCASE_LINES, len(exp)) for p in SHOWCASE_PRODUCERS}
    lines = []
    for i in SHOWCASE_LINES:
        rows = []
        for p in SHOWCASE_PRODUCERS:
            cells = []
            for e in SHOWCASE_READERS:
                got = R[p][e][SHOWCASE_FONT]["lines"][i]
                cells.append({"ok": got["ok"], "segs": diff_segments(exp[i], got["got"])})
            rows.append({"producer": p, "label": LABEL[p], "img": crops[p][i], "cells": cells})
        lines.append({"expected": exp[i], "rows": rows})
    return {"font": FONTS[SHOWCASE_FONT].family, "readers": [READER_LABEL[e] for e in SHOWCASE_READERS],
            "lines": lines}


def score_table(fonts, tier):
    _, rows = matrix(R, fonts, tier)
    return [{"producer": p, "label": LABEL[p], "proposal": p in PROPOSALS,
             "cells": [rows[p][e][0] for e in TU_ONLY + AT_AWARE], "n": rows[p]["PDFKit"][1]}
            for p in PRODUCERS]


def real_shots():
    """Fig 1: per app and PDF, the screenshot and the copied text against corpus/demo.txt."""
    expected = (CORPUS / "demo.txt").read_text(encoding="utf-8").splitlines()
    rows = []
    for key, label, reads in SHOT_READERS:
        cells = []
        for pdf, _ in SHOT_PDFS:
            src, rel = SHOTS / "out" / f"{key}-{pdf}.png", f"figures/real-{key}-{pdf}.png"
            shutil.copyfile(src, HERE / rel)
            pix = pymupdf.Pixmap(str(src))  # captured at 2x
            got = (SHOTS / "out" / f"{key}-{pdf}.txt").read_text(encoding="utf-8").splitlines()
            lines = [{"ok": e == g, "segs": diff_segments(e or "", g or "")}
                     for e, g in zip_longest(expected, got)]
            cells.append({"img": {"src": rel, "w": pix.width // 2, "h": pix.height // 2}, "lines": lines,
                          "exact": sum(line["ok"] for line in lines), "n": len(expected)})
        rows.append({"label": label, "reads": reads, "cells": cells})
    versions = (SHOTS / "out" / "versions.txt").read_text(encoding="utf-8").split("\n")
    files = []
    for pdf, label in SHOT_PDFS:  # the PDFs themselves, so readers can repeat the copy test
        rel = f"pdf/krilla-{pdf}.pdf"
        shutil.copyfile(SHOTS / "out" / f"krilla-{pdf}.pdf", HERE / rel)
        files.append({"label": label, "href": rel, "kb": round((HERE / rel).stat().st_size / 1024, 1)})
    return {"pdfs": [label for _, label in SHOT_PDFS], "rows": rows, "files": files,
            "versions": [v for v in versions if v]}


def glyph_view():
    """Fig 3: krilla main's PDF from Fig 1 glyph by glyph, with the rewrite's entries and Preview's copies."""
    src = (CORPUS / "demo.txt").read_text(encoding="utf-8").splitlines()
    gloss = (CORPUS / "demo.en.txt").read_text(encoding="utf-8").splitlines()
    main, rew = (glyphs.read(SHOTS / "out" / f"krilla-{v}.pdf", src, FONTS[SHOT_FONT].file) for v in ("main", "rewrite"))
    if rew["lines"] != main["lines"]:
        raise ValueError("the rewrite PDF draws different glyphs: it should change ToUnicode only")
    copies = {v: (SHOTS / "out" / f"preview-{v}.txt").read_text(encoding="utf-8").splitlines() for v in ("main", "rewrite")}
    s = main["size"] / main["upem"]
    default = set(TTFont(FONTS[SHOT_FONT].file).getBestCmap().values())  # glyphs a character maps to directly
    first, lines, top, bottom = {}, [], 0.0, 0.0
    for n, (line, text, en) in enumerate(zip(main["lines"], src, gloss, strict=True), 1):
        clusters = []
        for c in line:
            gl = []
            for k, (cid, dx, dy) in enumerate(c["glyphs"]):
                m, r, o = main["tounicode"][cid], rew["tounicode"][cid], main["outlines"][cid]
                if k == 0 and cid not in first:  # krilla sets a glyph's entry where it first starts a cluster
                    first[cid] = (n, c["text"])
                note = "" if not m or m == r else "first use" if first.get(cid) == (n, c["text"]) and k == 0 \
                    else f"from {first[cid][1]} · L{first[cid][0]}"
                top, bottom = min(top, dy - o["y1"] * s), max(bottom, dy - o["y0"] * s)
                gl.append({"cid": cid, "dx": dx, "dy": dy, "main": m, "rew": r, "note": note})
            clusters.append({"text": c["text"], "tag": glyphs.tag(c["text"]), "glyphs": gl,
                             "ok": "".join(g["main"] or "" for g in gl) == c["text"],
                             "variant": any(main["outlines"][g["cid"]]["name"] not in default for g in gl)})
        lines.append({"text": text, "gloss": en, "clusters": clusters,
                      "copies": [{"ok": copies[v][n - 1] == text, "segs": diff_segments(text, copies[v][n - 1])}
                                 for v in ("main", "rewrite")]})
    cl = [c for line in lines for c in line["clusters"]]
    tags = sorted({c["tag"] for c in cl if c["tag"]})
    var_tags = sorted({c["tag"] for c in cl if c["tag"] and c["variant"]})
    plain = [c for c in cl if len(c["glyphs"]) > 1 and not c["variant"]]
    return {"s": s, "top": top, "bottom": bottom, "lines": lines, "tags": tags, "varTags": var_tags,
            "plain": len(plain), "plainBad": sum(not c["ok"] for c in plain),
            "outlines": {cid: {k: o[k] for k in ("d", "x0", "x1", "name")} for cid, o in main["outlines"].items()}}


def internals(fonts):
    out = []
    for p in PRODUCERS:
        rs = [A[f"{p}/{f}"] for f in fonts if f"{p}/{f}" in A]
        out.append({
            "label": LABEL[p], "proposal": p in PROPOSALS,
            "kinds": sorted({fo["kind"] for r in rs for fo in r["fonts"]}),
            "spans": sum(r["actualtext_spans"] for r in rs),
            "multichar": sum(len(r["multichar_tounicode"]) for r in rs),
            "missing": sum(r["missing_tounicode"] for r in rs),
            "reencoded": sum(len(r["reencoded_glyphs"]) for r in rs),
        })
    return out


MX_SIMS = {"krilla-sim", "typst-sim", "krilla-a2u-sim"}
MX_TIERS = {"strict": M.STRICT, "am": M.AM, "chars": M.CHARS}
A2U_PROBE = "เมืองหลวง"  # a real-text line where the PDF/A-2u doubling is easy to see


def mx_pct(prods, fonts, doc, tier):
    return [{"label": M.LABEL[p].strip("*"), "proposal": p in MX_SIMS,
             "cells": [round(100 * sum(v) / len(v)) for v in (M.bools(p, fonts, r, doc, tier) for r in M.READERS)]}
            for p in prods]


def closest_line(text, target):
    lines = [l for l in text.splitlines() if l.strip()]
    return max(lines, key=lambda l: difflib.SequenceMatcher(a=target, b=l, autojunk=False).ratio())


def a2u_examples(font="Niramit"):
    src = next(l for l in (CORPUS / "real_th.txt").read_text(encoding="utf-8").splitlines() if A2U_PROBE in l)
    texts = {r: json.loads((RUN / f"text_matrix/{r}.json").read_text(encoding="utf-8")) for r in ("PDFKit", "MuPDF")}
    rows = []
    for prod, reader in (("krilla-upstream", "PDFKit"), ("krilla-a2u", "PDFKit"), ("krilla-a2u", "MuPDF"),
                         ("krilla-a2u-sim", "PDFKit"), ("krilla-a2u-sim", "MuPDF")):
        got = closest_line(texts[reader][f"{prod}/{font}/real.pdf"], src)
        rows.append({"label": M.LABEL[prod].strip("*"), "reader": READER_LABEL.get(reader, reader),
                     "ok": " ".join(got.split()) == " ".join(src.split()), "segs": diff_segments(src, got)})
    return {"src": src, "font": FONTS[font].family, "rows": rows}


def regress_rows(base, new, fonts, docs=("fresh", "mixed-fwd", "mixed-rev", "real")):
    out = []
    for r in M.READERS:
        cells = []
        for d in docs:
            b, n = M.bools(base, fonts, r, d), M.bools(new, fonts, r, d)
            cells.append([sum(x and not y for x, y in zip(b, n)), sum(y and not x for x, y in zip(b, n)), len(b)])
        out.append({"reader": r, "cells": cells})
    return out


def matrix_data():
    th_fonts, th_sets, _ = M.SETS["thai"]
    lo_fonts, _, _ = M.SETS["lao"]
    fresh = [{"label": M.LABEL[p].strip("*"), "proposal": p in MX_SIMS,
              **{f"{d}{r}": round(100 * sum(v) / len(v)) for r in ("PDFKit", "MuPDF")
                 for d, v in (("fresh", M.bools(p, th_fonts, r, "fresh")), ("mixed", M.bools(p, th_fonts, r, "mixed-fwd")))}}
             for p in M.BASE]
    lao_prods = ["krilla-upstream", "libreoffice", "xelatex", "lualatex-harf", "krilla-sim"]
    return {
        "readers": M.READERS, "tuOnly": M.TU_ONLY,
        "nRealTh": len(M.bools("krilla-upstream", th_fonts, "PDFKit", "real")),
        "nCases": len(M.load_cases(th_sets)), "nFonts": len(th_fonts),
        "nRealLo": len(M.bools("krilla-upstream", lo_fonts, "PDFKit", "real")),
        "real": {t: mx_pct(M.BASE, th_fonts, "real", v) for t, v in MX_TIERS.items()},
        "fresh": fresh,
        "modes": mx_pct([m for m in M.MODES if m not in MX_SIMS] + [m for m in M.MODES if m in MX_SIMS],
                        th_fonts, "real", M.STRICT),
        "a2u": a2u_examples(),
        "regress": regress_rows("krilla-upstream", "krilla-sim", th_fonts),
        "lao": {t: mx_pct(lao_prods, lo_fonts, "real", MX_TIERS[t]) for t in ("strict", "chars")},
    }


THREAD = runinfo.current("thread-411")  # thread-411: the cases posted on krilla#411, re-run
THREAD_READERS = ["PDFKit", "pdf.js", "PDFium", "poppler", "MuPDF"]
THREAD_FIGS = {  # case -> (producers in row order, crop shown above the table)
    "issue": (["krilla main", "krilla main + rewrite", "fork"], "krilla main - Sarabun.png"),
    "megacare": (["Typst 0.15.1", "Typst 0.15.1 ua-1", "Typst 0.15.1 + rewrite", "krilla main",
                  "krilla main + rewrite"], "Typst 0.15.1 - Niramit.png"),
}


def thread_data():
    rows = json.loads((THREAD / "results.json").read_text(encoding="utf-8"))
    out = {"readers": [READER_LABEL.get(r, r) for r in THREAD_READERS]}
    for case, (producers, shot) in THREAD_FIGS.items():
        rel = f"figures/thread-{case}.png"
        shutil.copyfile(THREAD / case / shot, HERE / rel)
        w, h = pymupdf.Pixmap(str(HERE / rel)).width, pymupdf.Pixmap(str(HERE / rel)).height
        table = []
        for r in rows:
            label = r["producer"] + ("" if r["mode"] == "default" else " " + r["mode"])
            if r["case"] != case or label not in producers:
                continue
            cells = []
            for rd in THREAD_READERS:
                got = r["readers"][rd]["lines"] or [""]
                cells.append([{"ok": ok, "segs": diff_segments(src, src if ok else closest_line("\n".join(got), src))}
                              for src, ok in zip(r["source"], r["readers"][rd]["exact"])])
            table.append({"label": label, "font": r["font"], "order": producers.index(label), "cells": cells})
        table.sort(key=lambda t: t["order"])
        out[case] = {"source": rows[[r["case"] for r in rows].index(case)]["source"],
                     "img": {"src": rel, "w": w // ZOOM, "h": h // ZOOM}, "rows": table}
    return out


TYPST = runinfo.current("typst-4225")  # typst-4225: every case reported on typst#4225, #7610, #8767, krilla#411
TYPST_READERS = ["Preview", "pdf.js", "PDFium", "poppler", "MuPDF", "pypdf"]
SCRIPT = {"th": "Thai", "hi": "Devanagari", "km": "Khmer", "bn": "Bengali", "ar": "Arabic", "fa": "Persian",
          "ur": "Urdu", "de": "Latin (DIN 91379)", "fr": "Latin (Monégasque)"}


def typst_data():
    """Typst main vs. main with each cluster kept in one text item, per reported case and reader."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("typst4225", ROOT.parent / "typst-4225" / "run.py")
    t = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t)
    lang = {c[0]: c[2] for c in t.CASES}
    # the text each case tests, as posted; the six DIN 91379 lines are shortened to the first one
    text = {c[0]: " / ".join(c[5]) if len(c[5]) <= 2 else f"{c[5][0].strip()} … ({len(c[5])} lines)" for c in t.CASES}
    by = {}
    for r in json.loads((TYPST / "results.json").read_text(encoding="utf-8")):
        by.setdefault(r["case"], {})[r["build"]] = r
    rows = []
    for case, b in by.items():
        m = b["main"]
        for tag, a, z in [("", "main", "patch"), ("+ ToUnicode rewrite", "main+rewrite", "patch+rewrite")]:
            if a in b:
                ref = m["source"].split()[0] + (", first post" if " OP" in m["source"] else "")
                rows.append({"script": SCRIPT[lang[case]], "source": ref, "extra": tag, "text": text[case], "lang": lang[case],
                             "font": m["font"] + (f" ({m['standard'].upper()})" if m["standard"] else ""),
                             "cells": [[b[a]["readers"][k]["exact"], b[z]["readers"][k]["exact"], b[a]["readers"][k]["of"]]
                                       for k in TYPST_READERS]})
    return {"readers": ["PDFKit (Preview)", "pdf.js (Firefox)", "PDFium (Chrome)", "poppler", "MuPDF", "pypdf"], "run": runinfo.run_id(TYPST), "rows": rows}


RTL = runinfo.current("rtl-actualtext")  # rtl-actualtext: Arabic ligatures copied reversed, three PDF rewrites
RTL_VARIANTS = [("as-is", "As Typst made it"), ("rev-entry", "Ligature text stored backwards"),
                ("glyph-at", "Each ligature given its own text with /ActualText"),
                ("run-at", "Each run given its text with /ActualText, no /ReversedChars")]


def rtl_data():
    """Source words copied exactly, summed over the Arabic, Persian and Urdu cases, Typst main."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("typst4225", ROOT.parent / "typst-4225" / "run.py")
    t = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t)
    src = {c[0]: c[5] for c in t.CASES}
    words = lambda s: s.replace("«", '"').replace("»", '"').split()  # PDFium mirrors the quotes
    tot = {v: [0] * len(TYPST_READERS) for v, _ in RTL_VARIANTS}
    n = 0
    for r in json.loads((RTL / "results.json").read_text(encoding="utf-8")):
        if r["build"] != "main":
            continue
        want = [w for l in src[r["case"]] for w in words(t.norm(l))]
        if r["variant"] == "as-is":
            n += len(want)
        for i, rd in enumerate(TYPST_READERS):
            got = words(" ".join(r["readers"][rd]["got"]))
            tot[r["variant"]][i] += sum(w in got for w in want)
    return {"words": n, "run": runinfo.run_id(RTL), "rows": [{"label": l, "cells": tot[v]} for v, l in RTL_VARIANTS]}


FIX = runinfo.current("typst-thai-fix")  # typst-thai-fix: both fixes on Wikipedia lines, and what still fails
FIX_BUILDS = [("main", "Typst main"), ("typst", "Typst fix"), ("both", "both fixes"), ("nospan", "fewer spans")]
FIX_READERS = [("PDFKit", "PDFKit (Preview)"), ("pdf.js", "pdf.js (Firefox)"), ("PDFium", "PDFium (Chrome)"),
               ("poppler", "poppler"), ("MuPDF", "MuPDF"), ("pypdf", "pypdf")]


def fix_data():
    """% of Wikipedia lines copied exactly (SARA AM as nikhahit + SARA AA counts), per language, build, reader."""
    wiki = json.loads((FIX / "results.json").read_text(encoding="utf-8"))["wiki"]
    pct = lambda c: 100 * sum(v["am"] for v in c.values()) // sum(v["of"] for v in c.values())  # as results.md
    lines = {lang: sum(v["of"] for v in by_b["main"]["PDFKit"].values()) for lang, by_b in wiki.items()}
    return {"run": runinfo.run_id(FIX), "builds": [l for _, l in FIX_BUILDS], "readers": [l for _, l in FIX_READERS],
            "lines": lines,
            "rows": {lang: [[pct(by_b[b][r]) for b, _ in FIX_BUILDS] for r, _ in FIX_READERS]
                     for lang, by_b in wiki.items()}}


def main():
    (HERE / "figures").mkdir(exist_ok=True)
    (HERE / "pdf").mkdir(exist_ok=True)
    thai = GROUPS["thai"]
    data = {
        "readers": TU_ONLY + AT_AWARE,
        "tuOnly": len(TU_ONLY),
        "real": real_shots(),
        "glyphs": glyph_view(),
        "showcase": showcase(),
        "thread": thread_data(),
        "typst": typst_data(),
        "rtl": rtl_data(),
        "fix": fix_data(),
        "strict": score_table(thai, "strict"),
        "chars": score_table(thai, "chars"),
        "latin": score_table(["LibertinusSerif"], "strict"),
        "deva": score_table(["NotoSerifDevanagari"], "strict"),
        "khmer": score_table(["KhmerSangamMN"], "strict"),
        "internals": internals(thai),
        "mx": matrix_data(),
        "versions": [f"run {runinfo.run_id(RUN)}"] + [f"{k}: {v}" for k, v in json.loads(
            (RUN / "run.json").read_text(encoding="utf-8"))["readers"].items()],
    }
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = (HERE / "page.template.html").read_text(encoding="utf-8").replace("__DATA__", blob)
    (HERE / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote {HERE / 'index.html'} and {len(list((HERE / 'figures').glob('*.png')))} figures")


if __name__ == "__main__":
    main()
