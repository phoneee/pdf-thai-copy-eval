"""Glyph-level view of a one-font Type0 PDF (krilla's output): every glyph as drawn, grouped into the
clusters the producer marked, with the text the PDF gives it.

Read straight from the content stream: Tm sets the origin, TJ/Tj advance by the /W widths, a
BDC /Span with /ActualText wraps one cluster. A glyph outside any span is a cluster of its own, whose
text is its ToUnicode entry. read() checks that the cluster texts of each line join to the source line.
"""
import io
import sys
from pathlib import Path

import pikepdf
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from analyze import original_index, outline_key, parse_tounicode  # noqa: E402

AC, RC, DC = set("ปฝฟ"), set("ญฐ"), set("ฎฏ")  # HarfBuzz Thai shaper consonant classes; the rest is NC
MARK_CLASS = {**dict.fromkeys("ัิีึื็ํ๎", "AV"), **dict.fromkeys("ฺุู", "BV"), **dict.fromkeys("่้๊๋์", "T")}


def _widths(cidfont):
    """/W array -> {cid: width in 1/1000 em}, plus /DW."""
    w, out, i = list(cidfont.get("/W", [])), {}, 0
    while i < len(w):
        first = int(w[i])
        if isinstance(w[i + 1], pikepdf.Array):
            out.update({first + k: float(v) for k, v in enumerate(w[i + 1])})
            i += 2
        else:
            out.update({c: float(w[i + 2]) for c in range(first, int(w[i + 1]) + 1)})
            i += 3
    return out, float(cidfont.get("/DW", 1000))


def _glyph_runs(page, widths, dw):
    """-> [(cid, x, y, span text or None, span number)] in content order."""
    runs, x, y, size, spans, n_spans = [], 0.0, 0.0, None, [], 0
    for operands, op in pikepdf.parse_content_stream(page):
        op = str(op)
        if op == "Tf":
            size = float(operands[1])
        elif op == "Tm":
            x, y = float(operands[4]), float(operands[5])
        elif op in ("Td", "TD", "T*", "'", '"', "Tc", "Tw", "Tz", "Ts"):
            raise ValueError(f"unexpected text operator {op}: extend _glyph_runs")
        elif op == "BDC":
            props = operands[1] if len(operands) == 2 else None
            text = str(props["/ActualText"]) if isinstance(props, pikepdf.Dictionary) and "/ActualText" in props else None
            n_spans += text is not None
            spans.append((text, n_spans) if text is not None else None)
        elif op == "BMC":
            spans.append(None)
        elif op == "EMC":
            spans.pop()
        elif op in ("Tj", "TJ"):
            items = operands[0] if op == "TJ" else [operands[0]]
            span = next((s for s in reversed(spans) if s), (None, None))
            for item in items:
                if isinstance(item, pikepdf.String):
                    b = bytes(item)
                    for i in range(0, len(b), 2):
                        cid = int.from_bytes(b[i:i + 2], "big")
                        runs.append((cid, x, y, *span))
                        x += widths.get(cid, dw) / 1000 * size
                else:
                    x -= float(item) / 1000 * size
    return runs, size


def _outlines(tt, cids, font_file):
    """-> {cid: {"d": SVG path in font units, "x0", "y0", "x1", "y1": ink bounds, "name": glyph name in font_file}}"""
    order, gs, orig = tt.getGlyphOrder(), tt.getGlyphSet(), original_index(font_file)
    out = {}
    for cid in sorted(cids):
        name = order[cid]  # CIDToGIDMap /Identity
        pen, bounds = SVGPathPen(gs), BoundsPen(gs)
        gs[name].draw(pen)
        gs[name].draw(bounds)
        x0, y0, x1, y1 = bounds.bounds or (0, 0, 0, 0)
        names = orig.get(outline_key(gs, name), ["?"])
        out[cid] = {"d": pen.getCommands(), "x0": x0, "y0": y0, "x1": x1, "y1": y1, "name": names[0]}
    return out


def tag(text):
    """HarfBuzz context of a Thai cluster: consonant class + mark stack, e.g. "AC+T"; "" for no marks."""
    if "ำ" in text:
        kind = "AM"
    else:
        kinds = [MARK_CLASS[c] for c in text if c in MARK_CLASS]
        kind = "+".join(dict.fromkeys(kinds))
    if not kind:
        return ""
    base = next((c for c in text if "ก" <= c <= "ฮ"), "")
    cls = "AC" if base in AC else "RC" if base in RC else "DC" if base in DC else "NC"
    return f"{cls}+{kind}"


def read(pdf_path, source_lines, font_file):
    """-> {"size", "upem", "outlines", "tounicode", "lines": [[{"text", "glyphs": [(cid, dx, dy)]}]]}
    One page, one Type0 font with a TrueType program; positions in pt from the cluster's first glyph."""
    pdf = pikepdf.open(pdf_path)
    if len(pdf.pages) != 1:
        raise ValueError(f"{pdf_path}: expected one page")
    page = pdf.pages[0]
    (font,) = page.Resources.Font.values()
    cidfont = font.DescendantFonts[0]
    if cidfont.get("/CIDToGIDMap") != pikepdf.Name.Identity:
        raise ValueError(f"{pdf_path}: expected /CIDToGIDMap /Identity")
    tounicode = parse_tounicode(font.ToUnicode)
    runs, size = _glyph_runs(page, *_widths(cidfont))

    lines = []
    for cid, x, y, span_text, span_no in runs:
        if not lines or abs(y - lines[-1]["y"]) > size:  # marks may sit on a shifted baseline, lines do not
            lines.append({"y": y, "clusters": []})
        cl = lines[-1]["clusters"]
        if span_no is not None and cl and cl[-1]["span"] == span_no:
            cl[-1]["glyphs"].append((cid, x, y))
        else:
            text = span_text if span_no is not None else tounicode.get(cid, "")
            cl.append({"span": span_no, "text": text, "glyphs": [(cid, x, y)]})
    out = []
    for line, src in zip(lines, source_lines, strict=True):
        if "".join(c["text"] for c in line["clusters"]) != src:
            raise ValueError(f"{pdf_path}: clusters do not join to the source line {src!r}")
        out.append([{"text": c["text"],
                     "glyphs": [(cid, round(gx - c["glyphs"][0][1], 3), round(gy - line["y"], 3))
                                for cid, gx, gy in c["glyphs"]]} for c in line["clusters"]])
    tt = TTFont(io.BytesIO(cidfont.FontDescriptor.FontFile2.read_bytes()))
    cids = {cid for cid, *_ in runs}
    return {"size": size, "upem": tt["head"].unitsPerEm, "outlines": _outlines(tt, cids, font_file),
            "tounicode": {cid: tounicode.get(cid) for cid in cids}, "lines": out}


if __name__ == "__main__":  # self-check: glyphs.py <pdf> <source.txt> <font file>
    assert tag("ป่") == "AC+T" and tag("ญู") == "RC+BV" and tag("น้ำ") == "NC+AM" and tag("ที่") == "NC+AV+T"
    assert tag("า") == "" and tag("ก็") == "NC+AV"
    if len(sys.argv) == 4:
        g = read(sys.argv[1], Path(sys.argv[2]).read_text(encoding="utf-8").splitlines(), sys.argv[3])
        for line in g["lines"]:
            print(" | ".join(f'{c["text"]}:' + ",".join(f'{g["outlines"][cid]["name"]}={g["tounicode"][cid]!r}'
                                                        for cid, *_ in c["glyphs"]) for c in line))
    print("ok")
