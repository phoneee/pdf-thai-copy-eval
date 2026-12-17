#!/usr/bin/env python3
"""Thai and Lao copy with both fixes: Typst keeps each cluster in one text item, krilla gives each
glyph of a Thai or Lao cluster its own ToUnicode text. Then: why do the lines that still fail fail?

  make typst-thai-fix     (or: python typst-thai-fix/run.py)

Builds (builds.json): typst-1af45c6 (main), typst-thai (Typst fixes), typst-thai-krilla (both
fixes), typst-thai-nospan (experiment: both fixes, fewer /ActualText spans).

1. wiki      Wikipedia lines (corpus/real_th.txt x 5 Thai fonts, real_lo.txt x 2 Lao fonts),
             share of lines copied exactly, scored as in producers/matrix.py.
2. words     short cases that show one cause each: what every reader copies, per build.
3. rewrites  some typst-thai-krilla PDFs edited by hand, to test one cause at a time.

Writes results/: run.json, pdf/ (not committed: some fonts may not be shared), results.json
and results.md.
"""
import json
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "lib"), str(HERE.parent / "producers")]
import builds  # noqa: E402
import extract  # noqa: E402
import matrix  # noqa: E402
import produce  # noqa: E402
import runinfo  # noqa: E402
from paths import CORPUS  # noqa: E402

import pymupdf  # noqa: E402

BUILDS = {"main": "typst-1af45c6", "typst": "typst-thai", "both": "typst-thai-krilla",
          "nospan": "typst-thai-nospan"}  # label -> build in builds.json
READERS = list(extract.EXTRACTORS)
WIKI = {"th": (["NotoSansThai", "THSarabunNew", "Kinnari", "Niramit", "Sarabun"], "real_th.txt"),
        "lo": (["NotoSansLao", "LaoSangamMN"], "real_lo.txt")}
# (id, font key in produce.FONTS, lines, what it shows)
WORDS = [
    ("doubled", "Sarabun", ["กซึ่งก กขึ้นก กสิ่งก กครั้งก", "กั้น ครั้ง ซึ่ง น้ำ"],
     "tone mark split into its own text item (typst#4225)"),
    ("raised", "NotoSansThai", ["ทั้งสิ้น เอเชียตะวันตก"],
     "GPOS-raised mark in a text object of its own inside the /ActualText span"),
    ("space", "NotoSansThai", ["สิทธิ์ มีความ ธิ มี ก มี"],
     "space after an /ActualText span that ends with a mark"),
    ("shifted", "Kinnari", ["เป็น ฝั่ง พื้นที่"], "mark shifted left over a tall consonant"),
    ("lao-ligature", "LaoSangamMN", ["ເຫຼົ່າ ພືດ ຫຼື ແຫຼ່ງ"],
     "HO+LO ligature first used in a cluster that can't be split"),
]


def read_all(pdf):
    def one(r):
        try:
            return r, extract.EXTRACTORS[r][0](pdf)
        except Exception as e:  # a crash is a result too
            return r, f"ERROR {e}"
    with ThreadPoolExecutor(len(READERS)) as ex:
        return dict(ex.map(one, READERS))


def compile_lines(build, font_key, lines, out):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as f:
        f.write("\n".join(lines) + "\n")
    font = produce.FONTS[font_key]._replace(corpus=Path(f.name))
    out.parent.mkdir(parents=True, exist_ok=True)
    produce.produce_typst(font, out, typst=builds.binary(BUILDS[build]))
    Path(f.name).unlink()


def wiki(run):
    res = {}
    for lang, (fonts, corpus) in WIKI.items():
        lines = [l for l in (CORPUS / corpus).read_text(encoding="utf-8").splitlines() if l]
        for b in BUILDS:
            for key in fonts:
                pdf = run / "pdf" / "wiki" / b / f"{key}.pdf"
                compile_lines(b, key, lines, pdf)
                for r, text in read_all(pdf).items():
                    ok = matrix.score_lines(lines, text)
                    c = res.setdefault(lang, {}).setdefault(b, {}).setdefault(r, {}).setdefault(
                        key, {"strict": 0, "am": 0, "of": len(lines)})
                    c["strict"] += sum(o[0] for o in ok)
                    c["am"] += sum(o[1] for o in ok)
            print(f"wiki {lang} {b}", file=sys.stderr)
    return res


def words(run):
    rows = []
    for cid, key, lines, what in WORDS:
        for b in BUILDS:
            pdf = run / "pdf" / "words" / f"{cid}-{b}.pdf"
            compile_lines(b, key, lines, pdf)
            got = {r: " ".join(t.split()) for r, t in read_all(pdf).items()}
            want = matrix.norm_t(" ".join(lines), "am")
            rows.append({"case": cid, "font": key, "what": what, "build": b, "text": got,
                         "ok": {r: matrix.norm_t(t, "am") == want for r, t in got.items()}})
    return rows


# --- rewrites: edit one thing in a typst-thai-krilla PDF and read it again ---

def tounicode(doc):
    """(xref of the ToUnicode stream, {cid: text}) of the one font in these PDFs."""
    for x in range(1, doc.xref_length()):
        if doc.xref_get_key(x, "Type")[1] == "/Font" and doc.xref_get_key(x, "ToUnicode")[0] == "xref":
            tu = int(doc.xref_get_key(x, "ToUnicode")[1].split()[0])
            s = doc.xref_stream(tu).decode("latin1")
            m = {int(a, 16): bytes.fromhex(t).decode("utf-16-be")
                 for a, t in re.findall(r"<([0-9A-Fa-f]{4})>\s*<([0-9A-Fa-f]*)>", s)}
            return tu, m
    raise ValueError("no ToUnicode")


def lit(cid):
    """A CID as krilla writes it in a literal string: two octal escapes."""
    return re.escape(f"\\{cid >> 8:03o}\\{cid & 255:03o}")


NO_AT = (r"/Span<</ActualText<[0-9A-Fa-f]*>>>BDC(.*?)EMC", r"\1")
RAISED_TM = r" 0 Tr/f0 16 Tf 1 0 0 -1 [\d.]+ (?!0 )(-?[\d.]+) Tm"  # a glyph run off the baseline


def raised_into_previous(s, _):
    """Put each raised glyph run into the text object before it (it is then drawn unraised)."""
    s = re.sub(r"\]TJ" + RAISED_TM + r"\[", "", s)
    return re.sub(r"\((\\\d{3}\\\d{3})\)Tj" + RAISED_TM + r"\[", r"[(\1)", s)


def raised_by_rise(s, _):
    """Raise with text rise (Ts) instead of a new text matrix: still one TJ per height."""
    return re.sub(RAISED_TM + r"(\[.*?\]TJ)", lambda m: f" {-float(m.group(1)):g} Ts {m.group(2)} 0 Ts", s)


def space_into_previous(s, cmap):
    sp = next(c for c, t in cmap.items() if t == " ")
    s = re.sub(NO_AT[0], NO_AT[1], s, flags=re.S)
    return re.sub(r"\]TJ\s*0 Tr/f0 16 Tf 1 0 0 -1 [\d.]+ 0 Tm\((" + lit(sp) + r")\)Tj", r"(\1)]TJ", s)


def drop_mark(s, cmap):
    """Remove SARA I (the mark before the space in ธิ มี), keep the space in its own object."""
    m = next(c for c, t in cmap.items() if t == "ิ")
    s = re.sub(NO_AT[0], NO_AT[1], s, flags=re.S)
    return re.sub(r"-?\d*\.?\d*\(" + lit(m) + r"\)", "", s)


# (case, variant, what, content-stream edit or None for a ToUnicode edit)
REWRITES = [
    ("raised", "as made", "", lambda s, _: s),
    ("raised", "no /ActualText", "spans removed", lambda s, _: re.sub(*NO_AT, s, flags=re.S)),
    ("raised", "text rise", "raised mark moved with Ts, still its own TJ", raised_by_rise),
    ("raised", "one TJ", "raised mark put in the TJ before it (drawn unraised)", raised_into_previous),
    ("space-only", "as made", "", lambda s, _: s),
    ("space-only", "space in the TJ before it", "spans removed, space joined to ธิ", space_into_previous),
    ("space-only", "mark removed", "spans removed, ิ deleted, space still alone", drop_mark),
    ("lao-ligature", "as made", "", lambda s, _: s),
    ("lao-ligature", "no ToUnicode for ◌ື", "the ToUnicode entry of the ◌ື glyph deleted", None),
]
REWRITE_SRC = {"raised": ("NotoSansThai", ["ทั้งสิ้น เอเชียตะวันตก"]),
               "space-only": ("NotoSansThai", ["ธิ มี"]),
               "lao-ligature": ("LaoSangamMN", ["ເຫຼົ່າ ພືດ ຫຼື"])}


def rewrites(run):
    rows = []
    for case, (key, lines) in REWRITE_SRC.items():
        compile_lines("both", key, lines, run / "pdf" / "rewrites" / f"{case}.pdf")
    for i, (case, variant, what, edit) in enumerate(REWRITES):
        doc = pymupdf.open(run / "pdf" / "rewrites" / f"{case}.pdf")
        tu, cmap = tounicode(doc)
        if edit is None:
            cid = next(c for c, t in cmap.items() if t == "ື")
            s = doc.xref_stream(tu).decode("latin1")
            doc.update_stream(tu, re.sub(f"<{cid:04X}>\\s*<[0-9A-Fa-f]*>", f"<{cid:04X}> <>", s).encode("latin1"))
        else:
            x = doc[0].get_contents()[0]
            before = doc.xref_stream(x).decode("latin1")
            after = edit(before, cmap)
            if variant != "as made" and after == before:
                raise SystemExit(f"rewrite {case}/{variant} changed nothing")
            doc.update_stream(x, after.encode("latin1"))
        out = run / "pdf" / "rewrites" / f"{case}-{i}.pdf"
        doc.save(out)
        text = {r: " ".join(t.split()) for r, t in read_all(out).items()}
        rows.append({"case": case, "variant": variant, "what": what, "text": text})
    return rows


def pct(c):
    of = sum(v["of"] for v in c.values())
    s, a = (100 * sum(v[k] for v in c.values()) // of for k in ("strict", "am"))
    return f"{s}%" if s == a else f"{s}% / {a}%"


def write_md(run, res):
    md = [f"# typst-thai-fix results, run {runinfo.run_id(run)}", "", runinfo.describe(run),
          "## 1. Wikipedia lines copied exactly", "",
          "Two numbers: exact / with SARA AM copied as nikhahit + SARA AA counted as equal.", ""]
    names = {"th": "Thai, 120 lines x 5 fonts", "lo": "Lao, 35 lines x 2 fonts"}
    for lang, by_build in res["wiki"].items():
        md += [f"### {names[lang]}", "", "| reader | " + " | ".join(BUILDS) + " |",
               "|---|" + "---|" * len(BUILDS)]
        md += [f"| {r} | " + " | ".join(pct(by_build[b][r]) for b in BUILDS) + " |" for r in READERS]
        md += ["", "Failing lines per font, PDFium and poppler (both fixes):", ""]
        for r in ("PDFium", "poppler", "MuPDF"):
            c = by_build["both"][r]
            md.append(f"- {r}: " + ", ".join(f"{k} {v['of'] - v['am']}" for k, v in c.items()))
        md.append("")
    md += ["## 2. Short cases", "", "✓ = copied exactly (SARA AM as nikhahit + SARA AA counts).", ""]
    for cid, key, lines, what in WORDS:
        md += [f"### `{cid}`: {what} ({key})", "", f"Source: `{' / '.join(lines)}`", "",
               "| build | " + " | ".join(READERS) + " |", "|---|" + "---|" * len(READERS)]
        for row in (w for w in res["words"] if w["case"] == cid):
            md.append(f"| {row['build']} | " + " | ".join(
                ("✓" if row["ok"][r] else f"`{row['text'][r]}`") for r in READERS) + " |")
        md.append("")
    md += ["## 3. Rewrites of typst-thai-krilla PDFs", ""]
    for case in REWRITE_SRC:
        md += [f"### `{case}`: `{' / '.join(REWRITE_SRC[case][1])}`", "",
               "| variant | PDFium | poppler | MuPDF | PDFKit |", "|---|---|---|---|---|"]
        md += [f"| {w['variant']} | " + " | ".join(f"`{w['text'][r]}`" for r in
                                                  ("PDFium", "poppler", "MuPDF", "PDFKit")) + " |"
               for w in res["rewrites"] if w["case"] == case]
        md.append("")
    (run / "results.md").write_text("\n".join(md), encoding="utf-8")


def main():
    run = runinfo.new_run("typst-thai-fix", list(BUILDS.values()))
    res = {"wiki": wiki(run), "words": words(run), "rewrites": rewrites(run)}
    (run / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    write_md(run, res)
    print(run / "results.md")


if __name__ == "__main__":
    main()
