#!/usr/bin/env python3
"""Simulate a ToUnicode policy change on krilla's own output, nothing else.

Policy (what xdvipdfmx does, see tt_cmap.c): every glyph maps to the text of
its own nominal character: reverse cmap, then reverse GSUB single/alternate/
ligature lookups. Cluster text is never written into one glyph's entry.
/ActualText spans, fonts and content streams are left exactly as krilla wrote
them, so only the CMap differs.

Usage: sim_perglyph.py [--conservative] <in-dir> <out-dir>
  --conservative: only replace entries of glyphs that krilla itself drew inside
  an /ActualText span (i.e. where it gave up on ToUnicode); every other entry,
  e.g. a one-glyph ligature cluster, is kept as krilla wrote it.

A glyph GSUB reaches along several paths (Lao Sangam MN's niggahita+tone glyph:
a single substitution from the tone alone, and a ligature of both) has several
candidate texts. Only ligature paths count as alternatives: a single-substitution
alternative (Kinnari's SARA AA, also reached from SARA AM) would, once picked,
change every later use of a common glyph. krilla knows the cluster text when it first registers a glyph,
so at that first use the candidate is taken that makes the span's glyph texts
concatenate to the span text; otherwise the reverse-lookup text stays.
"""
import sys
from functools import lru_cache
from itertools import product
from pathlib import Path

import pikepdf
from fontTools.ttLib import TTFont

from analyze import FONTS, font_program, original_index, outline_key, parse_tounicode, used_codes


@lru_cache(maxsize=None)
def nominal_text(font_file):
    """-> (glyph name -> text, from reverse cmap then reverse GSUB (to a fixpoint),
           glyph name -> [that text, then the text of every ligature path to it])"""
    f = TTFont(font_file)
    cmap = sorted(f.getBestCmap().items())
    # Legacy Thai fonts also map positional mark variants to Private Use code
    # points (U+F700..); like xdvipdfmx, use PUA only after GSUB found nothing.
    is_pua = lambda cp: 0xE000 <= cp <= 0xF8FF
    text = {}
    for cp, name in cmap:
        if not is_pua(cp):
            text.setdefault(name, chr(cp))
    edges = []  # (output glyph, [input glyphs])
    lookups = f["GSUB"].table.LookupList.Lookup if "GSUB" in f else []
    for lookup in lookups:
        for st in lookup.SubTable:
            kind = lookup.LookupType
            if kind == 7:
                kind, st = st.ExtensionLookupType, st.ExtSubTable
            if kind == 1:
                edges += [(o, [i]) for i, o in st.mapping.items()]
            elif kind == 3:
                edges += [(o, [i]) for i, alts in st.alternates.items() for o in alts]
            elif kind == 4:
                edges += [(lig.LigGlyph, [first] + list(lig.Component))
                          for first, ligs in st.ligatures.items() for lig in ligs]
    changed = True
    while changed:
        changed = False
        for out, ins in edges:
            if out not in text and all(i in text for i in ins):
                text[out] = "".join(text[i] for i in ins)
                changed = True
    for cp, name in cmap:
        text.setdefault(name, chr(cp))
    alts = {}
    for out, ins in edges:
        if len(ins) > 1 and out in text and all(i in text for i in ins):
            alts.setdefault(out, [text[out]]).append("".join(text[i] for i in ins))
    return text, {n: list(dict.fromkeys(ts)) for n, ts in alts.items()}


def to_cmap(mapping):
    def hx(s):
        return s.encode("utf-16-be").hex().upper()
    items = sorted(mapping.items())
    chunks = [items[i:i + 100] for i in range(0, len(items), 100)]
    body = "".join(f"{len(c)} beginbfchar\n" + "".join(f"<{k:04X}> <{hx(v)}>\n" for k, v in c) + "endbfchar\n"
                   for c in chunks)
    return ("/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
            "/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
            "1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n"
            f"{body}endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n").encode()


@lru_cache(maxsize=None)
def _original_index(font_file):
    return original_index(font_file)


def simulate(src, dst, conservative=False, font_key=None):
    """font_key defaults to the file stem (out/<producer>/<font>.pdf layout)."""
    font_file = FONTS[font_key or src.stem][0]
    names_by_outline, (text, alts) = _original_index(font_file), nominal_text(font_file)
    pdf = pikepdf.open(src)
    codes, _, in_span, spans = used_codes(pdf)
    unresolved = 0
    fonts, entries, choices = {}, {}, {}  # choices: (font objgen, cid) -> candidate texts, if > 1
    for page in pdf.pages:
        for _, font in page.Resources.get("/Font", {}).items():
            if font.get("/Subtype") != "/Type0" or font.objgen not in codes or font.objgen in fonts:
                continue
            fonts[font.objgen] = font
            _, glyphset, gname = font_program(font)
            old = parse_tounicode(font["/ToUnicode"]) if "/ToUnicode" in font else {}
            new = {}
            for cid in codes[font.objgen]:
                if conservative and cid not in in_span[font.objgen] and old.get(cid):
                    new[cid] = old[cid]
                    continue
                cands = names_by_outline.get(outline_key(glyphset, gname(cid)), [])
                texts = [text[n] for n in cands if n in text]
                # identical outlines (e.g. every blank glyph) are ambiguous: keep
                # krilla's entry when it is one of the candidates' own text
                t = old.get(cid) if old.get(cid) in texts else next(iter(texts), None)
                if t is None:
                    unresolved += 1
                    t = old.get(cid)
                if t:
                    new[cid] = t
                    options = list(dict.fromkeys([t, *(a for n in cands if text.get(n) == t for a in alts.get(n, []))]))
                    if len(options) > 1:
                        choices[font.objgen, cid] = options
            entries[font.objgen] = new
    picked = pick_by_cluster(entries, choices, spans)
    for ref, font in fonts.items():
        cmap = {cid: picked.get((ref, cid), t) for cid, t in entries[ref].items()}
        font["/ToUnicode"] = pikepdf.Stream(pdf, to_cmap(cmap))
    dst.parent.mkdir(parents=True, exist_ok=True)
    pdf.save(dst)
    return unresolved


def pick_by_cluster(entries, choices, spans):
    """-> {(font objgen, cid): text}: for glyphs with several candidates, the one that at the
    glyph's first use makes the span's glyph texts concatenate to the span text."""
    picked, decided = {}, set()
    for span_text, glyphs in spans:
        open_ = list(dict.fromkeys(g for g in glyphs if g in choices and g not in decided))
        decided.update(open_)
        for combo in product(*(choices[g] for g in open_)):
            trial = {**picked, **dict(zip(open_, combo))}
            if "".join(trial.get(g, entries[g[0]].get(g[1], "")) for g in glyphs) == span_text:
                picked = trial
                break
    return picked


def main(args):
    conservative = "--conservative" in args
    src_dir, dst_dir = [a for a in args if a != "--conservative"]
    for src in sorted(Path(src_dir).glob("*.pdf")):
        n = simulate(src, Path(dst_dir) / src.name, conservative)
        print(f"{src.name}: rewritten, {n} glyph(s) kept krilla's entry (no nominal text found)")


if __name__ == "__main__":
    main(sys.argv[1:])
