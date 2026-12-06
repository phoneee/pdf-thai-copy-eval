#!/usr/bin/env python3
"""Score extracted text against each font's corpus.

Comparison tiers per corpus line (each extracted line is used at most once):
  strict  - whitespace runs collapsed to one space, otherwise byte-exact
  no-cf   - strict, plus Unicode format chars (Cf, e.g. U+2060) removed
  nfkc    - no-cf, plus NFKC (treats SARA AM U+0E33 == NIKHAHIT+SARA AA U+0E4D U+0E32)
  chars   - nfkc, plus all whitespace removed (ignores missing/spurious spaces)
CER = Levenshtein(expected_doc, extracted_doc) / len(expected_doc), strict tier.

Writes results.json and prints one summary matrix per font group and tier.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

from rapidfuzz.distance import Levenshtein

from produce import FONTS

import runinfo
TIERS = ("strict", "no-cf", "nfkc", "chars")
GROUPS = {
    "thai": [k for k, f in FONTS.items() if f.script == "Thai"],
    "lao": [k for k, f in FONTS.items() if f.script == "Lao"],
    "other": [k for k, f in FONTS.items() if f.script not in ("Thai", "Lao")],
}


def norm(s, tier):
    s = re.sub(r"\s+", " ", s).strip()
    if tier != "strict":
        s = "".join(c for c in s if unicodedata.category(c) != "Cf")
    if tier in ("nfkc", "chars"):
        s = unicodedata.normalize("NFKC", s)
    if tier == "chars":
        s = re.sub(r"\s", "", s)
    return s


POS_WEIGHT = 3  # display pairing only; never changes a pass/fail


def match_lines(expected, got_lines, tier):
    """Pass 1: an expected line passes if some unused extracted line equals it
    (extractors may emit mark-only lines, so order is not trusted).
    Pass 2 (display only): pair each failing line with the unused line that
    minimises edit distance + POS_WEIGHT * distance from its expected position."""
    pool = [norm(l, tier) for l in got_lines]
    exp_n = [norm(e, tier) for e in expected]
    used, got = set(), [None] * len(expected)
    for k, e in enumerate(exp_n):
        hit = next((i for i, g in enumerate(pool) if i not in used and g == e), None)
        if hit is not None:
            used.add(hit)
            got[k] = pool[hit]
    scale = len(pool) / max(1, len(expected))
    for k, e in enumerate(exp_n):
        if got[k] is not None:
            continue
        cands = [i for i in range(len(pool)) if i not in used]
        best = min(cands, key=lambda i: Levenshtein.distance(e, pool[i]) + POS_WEIGHT * abs(i - k * scale),
                   default=None)
        if best is not None:
            used.add(best)
        got[k] = "" if best is None else pool[best]
    return [(x, g, g == e) for x, g, e in zip(expected, got, exp_n)]


def score_text(expected, raw):
    got_lines = [l for l in raw.splitlines() if l.strip()]
    res = {"n": len(expected)}
    for tier in TIERS:
        pairs = match_lines(expected, got_lines, tier)
        res[tier] = sum(ok for _, _, ok in pairs)
        if tier == "strict":
            res["lines"] = [{"expected": e, "got": g, "ok": ok} for e, g, ok in pairs]
    exp_doc = norm("\n".join(expected), "strict")
    got_doc = norm("\n".join(got_lines), "strict")
    res["cer"] = Levenshtein.distance(exp_doc, got_doc) / len(exp_doc)
    res["cf_chars"] = sum(unicodedata.category(c) == "Cf" for c in raw)
    return res


def matrix(results, fonts, tier):
    extractors = sorted({e for p in results.values() for e in p})
    rows = {}
    for producer, per_ext in results.items():
        cells = {}
        for e in extractors:
            cs = [per_ext.get(e, {}).get(f) for f in fonts]
            cs = [c for c in cs if c]
            cells[e] = (sum(c[tier] for c in cs), sum(c["n"] for c in cs))
        rows[producer] = cells
    return extractors, rows


def main():
    run = runinfo.current("producers")
    results = {}
    for txt in sorted((run / "text").glob("*/*/*.txt")):
        extractor, producer, font = txt.parent.parent.name, txt.parent.name, txt.stem
        results.setdefault(producer, {}).setdefault(extractor, {})[font] = score_text(
            FONTS[font].lines(), txt.read_text(encoding="utf-8")
        )
    (run / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")

    tiers = sys.argv[1:] or ["strict"]
    for group, fonts in GROUPS.items():
        for tier in tiers:
            extractors, rows = matrix(results, fonts, tier)
            print(f"\n[{group} fonts: {', '.join(fonts)}] exact lines, tier={tier}")
            print(f"{'producer':20}" + "".join(f"{e:>13}" for e in extractors))
            for producer, cells in rows.items():
                print(f"{producer:20}" + "".join(f"{'%d/%d' % cells[e]:>13}" for e in extractors))


if __name__ == "__main__":
    main()
