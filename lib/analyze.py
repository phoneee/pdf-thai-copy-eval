#!/usr/bin/env python3
"""Describe how each producer encodes text: font types, ToUnicode, /ActualText,
and whether one glyph is emitted under several codes (glyph re-encoding).

Glyph identity is recovered by hashing outlines of the embedded font program
and matching them against the original font, so it works across subsetters.

Usage: analyze.py [pdf ...]   (default: all <run>/out/*/*.pdf of the producers run -> <run>/analysis.json)
"""
import hashlib
import io
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import pikepdf
from fontTools.cffLib import CFFFontSet
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.t1Lib import T1Font
from fontTools.ttLib import TTFont

import runinfo  # noqa: E402
from produce import FONTS  # noqa: E402


def outline_key(glyphset, name):
    pen = DecomposingRecordingPen(glyphset)
    glyphset[name].draw(pen)
    flat = [(op, tuple((round(x), round(y)) for x, y in args)) for op, args in pen.value]
    return hashlib.sha1(repr(flat).encode()).hexdigest()[:12] if flat else "empty"


def original_index(font_file):
    f = TTFont(font_file)
    gs = f.getGlyphSet()
    rev = defaultdict(list)
    for name in f.getGlyphOrder():
        rev[outline_key(gs, name)].append(name)
    return rev


def parse_tounicode(stream):
    data = stream.read_bytes().decode("latin-1")
    out = {}
    for block in re.findall(r"beginbfchar(.*?)endbfchar", data, re.S):
        for src, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>", block):
            out[int(src, 16)] = bytes.fromhex(dst).decode("utf-16-be", "replace")
    for block in re.findall(r"beginbfrange(.*?)endbfrange", data, re.S):
        for lo, hi, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f]*>|\[[^\]]*\])", block):
            lo, hi = int(lo, 16), int(hi, 16)
            if dst.startswith("["):
                for i, d in enumerate(re.findall(r"<([0-9A-Fa-f]*)>", dst)):
                    out[lo + i] = bytes.fromhex(d).decode("utf-16-be", "replace")
            else:
                base = bytes.fromhex(dst[1:-1])
                for i in range(hi - lo + 1):
                    b = base[:-1] + bytes([base[-1] + i])
                    out[lo + i] = b.decode("utf-16-be", "replace")
    return out


def used_codes(pdf):
    """-> (font objgen -> codes shown, /ActualText span count,
           font objgen -> codes shown inside an /ActualText span,
           [(span text, [(font objgen, code), ...])] in content order, innermost span)"""
    codes, actual, in_span, spans = defaultdict(set), 0, defaultdict(set), []
    for page in pdf.pages:
        fonts = page.Resources.get("/Font", {})
        two_byte = {k: fonts[k].get("/Subtype") == "/Type0" for k in fonts.keys()}
        cur, stack = None, []  # stack: per open marked-content, its span record if /ActualText else None
        for operands, op in pikepdf.parse_content_stream(page):
            op = str(op)
            if op == "Tf":
                cur = str(operands[0])
            elif op == "BMC":
                stack.append(None)
            elif op == "EMC" and stack:
                stack.pop()
            elif op == "BDC":
                props = operands[1] if len(operands) == 2 else None
                if isinstance(props, pikepdf.Name):
                    props = page.Resources.get("/Properties", {}).get(props, {})
                is_at = isinstance(props, pikepdf.Dictionary) and "/ActualText" in props
                actual += is_at
                rec = (str(props["/ActualText"]), []) if is_at else None
                spans += [rec] if rec else []
                stack.append(rec)
            elif op in ("Tj", "TJ", "'", '"') and cur:
                strings = operands[0] if op == "TJ" else [operands[-1]]
                open_spans = [s for s in stack if s is not None]
                for s in strings:
                    if isinstance(s, pikepdf.String):
                        b = bytes(s)
                        step = 2 if two_byte[cur] else 1
                        ref = fonts[cur].objgen
                        seq = [int.from_bytes(b[i:i + step], "big") for i in range(0, len(b), step)]
                        codes[ref] |= set(seq)
                        if open_spans:
                            in_span[ref] |= set(seq)
                            open_spans[-1][1].extend((ref, c) for c in seq)
    return codes, actual, in_span, spans


def font_program(font):
    """-> (kind, glyphset, code->glyphname fn)"""
    if font["/Subtype"] == "/Type0":
        cid = font["/DescendantFonts"][0]
        fd = cid["/FontDescriptor"]
        if "/FontFile2" in fd:
            tt = TTFont(io.BytesIO(fd["/FontFile2"].read_bytes()))
            order = tt.getGlyphOrder()
            m = cid.get("/CIDToGIDMap")
            if isinstance(m, pikepdf.Stream):
                raw = m.read_bytes()
                g = lambda c: order[int.from_bytes(raw[2 * c:2 * c + 2], "big")]
            else:
                g = lambda c: order[c]
            return "CIDFontType2", tt.getGlyphSet(), g
        cff = CFFFontSet()
        cff.decompile(io.BytesIO(fd["/FontFile3"].read_bytes()), None)
        top = cff[cff.fontNames[0]]
        cs = top.CharStrings
        if hasattr(top, "ROS"):
            g = lambda c: f"cid{c:05d}"
        else:
            names = top.charset
            g = lambda c: names[c]
        return "CIDFontType0C", cs, g
    if font["/Subtype"] == "/Type3":
        return "Type3", None, None
    fd = font["/FontDescriptor"]
    enc = font.get("/Encoding")
    diffs = {}
    if isinstance(enc, pikepdf.Dictionary) and "/Differences" in enc:
        code = 0
        for item in enc["/Differences"]:
            if isinstance(item, int):
                code = int(item)
            else:
                diffs[code] = str(item)[1:]
                code += 1
    if "/FontFile2" in fd:
        tt = TTFont(io.BytesIO(fd["/FontFile2"].read_bytes()))
        cmap = {}
        for t in tt["cmap"].tables:
            for k, v in t.cmap.items():
                cmap.setdefault(k & 0xFF if t.platformID == 3 and t.platEncID == 0 else k, v)
        return "TrueType(simple)", tt.getGlyphSet(), lambda c: cmap.get(c)
    if "/FontFile" in fd:  # classic Type 1: cleartext + binary eexec section
        t1 = T1Font.__new__(T1Font)  # T1Font() insists on a path; feed bytes directly
        t1.data, t1.encoding = fd["/FontFile"].read_bytes(), "ascii"
        t1.parse()
        builtin = t1.font.get("Encoding") or []
        builtin = builtin if isinstance(builtin, list) else []
        return "Type1(simple)", t1.getGlyphSet(), lambda c: diffs.get(c) or (builtin[c] if c < len(builtin) else None)
    cff = CFFFontSet()
    cff.decompile(io.BytesIO(fd["/FontFile3"].read_bytes()), None)
    top = cff[cff.fontNames[0]]
    builtin = top.Encoding if isinstance(top.Encoding, list) else []
    return "Type1C(simple)", top.CharStrings, lambda c: diffs.get(c) or (builtin[c] if c < len(builtin) else None)


def analyze(path):
    font_key = path.stem
    orig = original_index(FONTS[font_key][0])
    pdf = pikepdf.open(path)
    codes, actual, _, _ = used_codes(pdf)
    report = {"actualtext_spans": actual, "fonts": [], "glyphs": {}}
    glyph_uses = defaultdict(set)  # original glyph -> {(font#, code, text)}
    for page in pdf.pages:
        for name, font in page.Resources.get("/Font", {}).items():
            if font.objgen not in codes or any(f["ref"] == font.objgen[0] for f in report["fonts"]):
                continue
            kind, gs, g = font_program(font)
            tu = parse_tounicode(font["/ToUnicode"]) if "/ToUnicode" in font else {}
            fi = len(report["fonts"])
            report["fonts"].append({"ref": font.objgen[0], "kind": kind, "codes": len(codes[font.objgen]),
                                    "has_tounicode": bool(tu)})
            for c in sorted(codes[font.objgen]):
                if gs is None:
                    gname = f"type3:{c}"
                else:
                    try:
                        gname = "/".join(orig.get(outline_key(gs, g(c)), ["?" + str(g(c))]))
                    except Exception:
                        gname = f"?code{c}"
                glyph_uses[gname].add((fi, c, tu.get(c)))
    # re-encoded: more codes than original glyphs sharing that outline
    multi = {k: sorted(v, key=str) for k, v in glyph_uses.items()
             if len({(f, c) for f, c, _ in v}) > len(k.split("/"))
             and not k.startswith("type3") and ".notdef" not in k.split("/")}  # .notdef = unresolved code
    report["glyphs_used"] = len(glyph_uses)
    report["codes_used"] = sum(len(v) for v in glyph_uses.values())
    report["reencoded_glyphs"] = {k: [[f, c, t] for f, c, t in v] for k, v in multi.items()}
    report["multichar_tounicode"] = sorted({t for v in glyph_uses.values() for _, _, t in v if t and len(t) > 1})
    report["missing_tounicode"] = sum(1 for v in glyph_uses.values() for _, _, t in v if t is None)
    return report


def main(paths):
    run = None if paths else runinfo.current("producers")
    paths = [Path(p) for p in paths] or sorted((run / "out").glob("*/*.pdf"))
    allr = {}
    for p in paths:
        r = analyze(p)
        allr[f"{p.parent.name}/{p.stem}"] = r
        kinds = ",".join(sorted({f["kind"] for f in r["fonts"]}))
        print(f"{p.parent.name + '/' + p.stem:34} fonts={len(r['fonts'])} {kinds:28} glyphs={r['glyphs_used']:3} "
              f"codes={r['codes_used']:3} reencoded={len(r['reencoded_glyphs']):2} actualtext={r['actualtext_spans']:3} "
              f"multichar={len(r['multichar_tounicode']):2} noTU={r['missing_tounicode']}")
    if not sys.argv[1:]:
        (run / "analysis.json").write_text(json.dumps(allr, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
