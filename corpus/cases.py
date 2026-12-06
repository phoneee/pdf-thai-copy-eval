#!/usr/bin/env python3
"""Generate the systematic test sets (cases/*.json) and the real-text corpora.

Sets, each with a stated source so no case is hand-picked:
  thai_matrix   consonant class x mark stack, from HarfBuzz's Thai shaper
                (hb-ot-shaper-thai.cc @ 9644ff2a: NC/AC/RC/DC x AV/BV/T, the contexts in
                which a font draws a different glyph for the same character), plus SARA AM.
  thai_sara_am  every distinct Thai input of HarfBuzz test/shape/data/in-house/tests/sara-am.tests.
  lao_matrix    the same stacks for Lao (HarfBuzz shapes Lao with the Thai shaper).
  lao_sara_am   the Lao inputs of the same file.
Every Thai case is labelled with WTT 2.0 strict validity, as implemented by libthai
(src/thctype/wtt.c @ e11aab1d, th_isaccept with ISC_STRICT).

Real text: the first lines of Wikipedia articles (CC BY-SA 4.0), revision ids in realtext/*.json.

Usage: python corpus/cases.py   -> corpus/cases/*.json, corpus/real_th.txt, corpus/real_lo.txt
"""
import json
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases"

# --- HarfBuzz Thai shaper classes -------------------------------------------------------
THAI_CONSONANTS = [("ก", "NC"), ("ป", "AC"), ("ฬ", "NC, tall (AC commented out in HarfBuzz)"),
                   ("ญ", "RC"), ("ฎ", "DC")]
THAI_STACKS = {
    "T": ["่", "้", "๊", "๋", "์"],
    "AV": ["ั", "ิ", "ี", "ึ", "ื", "็", "ํ", "๎"],
    "AV+T": ["ั้", "ิ่", "ี้", "ึ่", "ื้", "ิ์"],
    "BV": ["ุ", "ู", "ฺ"],
    "BV+T": ["ุ่", "ู้"],
    "AM": ["ำ", "่ำ", "้ำ"],
}
LAO_CONSONANTS = [("ກ", "base"), ("ປ", "base")]
LAO_STACKS = {
    "T": ["່", "້", "໊", "໋"],
    "AV": ["ັ", "ິ", "ີ", "ຶ", "ື", "ົ", "ໍ"],
    "AV+T": ["ັ້", "ິ່", "ີ້", "ຶ່", "ື້"],
    "BV": ["ຸ", "ູ", "ຼ"],
    "BV+T": ["ຸ່", "ູ້"],
    "AM": ["ຳ", "່ຳ", "້ຳ"],
}

# sara-am.tests @ harfbuzz 9644ff2a, column 3 (input code points), deduplicated
HB_SARA_AM_URL = ("https://github.com/harfbuzz/harfbuzz/blob/9644ff2a0f4ec0e0185438b052e28866e18cf761/"
                  "test/shape/data/in-house/tests/sara-am.tests")

# --- WTT 2.0 (libthai wtt.c) ---------------------------------------------------------------
CTRL, NON, CONS, LV, FV1, FV2, FV3, BV1, BV2, BD, TONE, AD1, AD2, AD3, AV1, AV2, AV3 = range(17)
CP, XC, AC, RJ, SR = 1, 2, 3, 4, 5
WTT_CLASS = {**{0x0E01 + i: CONS for i in range(0x2E)}, 0x0E24: FV3, 0x0E26: FV3,
             0x0E30: FV1, 0x0E31: AV2, 0x0E32: FV1, 0x0E33: FV1, 0x0E34: AV1, 0x0E35: AV3,
             0x0E36: AV2, 0x0E37: AV3, 0x0E38: BV1, 0x0E39: BV2, 0x0E3A: BD,
             **{c: LV for c in range(0x0E40, 0x0E45)}, 0x0E45: FV2, 0x0E47: AD2,
             **{c: TONE for c in range(0x0E48, 0x0E4C)}, 0x0E4C: AD1, 0x0E4D: AD1, 0x0E4E: AD3}
WTT_OP = [  # row: leading class, column: following class (Table 2: WTT I/O sequence check rules)
    [XC, AC, AC, AC, AC, AC, AC, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, SR, SR, AC, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, AC, SR, AC, CP, CP, CP, CP, CP, CP, CP, CP, CP, CP],
    [XC, SR, AC, SR, SR, SR, SR, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, AC, SR, AC, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, AC, SR, AC, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, SR, AC, SR, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, AC, SR, AC, RJ, RJ, RJ, CP, CP, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, SR, SR, AC, RJ, RJ, RJ, CP, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, SR, SR, AC, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, AC, AC, AC, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, SR, SR, AC, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, SR, SR, AC, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, SR, SR, AC, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, SR, SR, AC, RJ, RJ, RJ, CP, CP, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, SR, SR, AC, RJ, RJ, RJ, CP, RJ, RJ, RJ, RJ, RJ, RJ],
    [XC, AC, AC, AC, SR, SR, AC, RJ, RJ, RJ, CP, RJ, CP, RJ, RJ, RJ, RJ],
]


def wtt_strict_ok(text):
    """True if every adjacent pair passes libthai's th_isaccept(c1, c2, ISC_STRICT)."""
    cls = [WTT_CLASS.get(ord(c), NON) for c in text]
    return all(WTT_OP[a][b] not in (RJ, SR) for a, b in zip(cls, cls[1:]))


def matrix(script, consonants, stacks):
    out = []
    for cons, cclass in consonants:
        for kind, marks in stacks.items():
            for m in marks:
                text = cons + m
                case = {"set": f"{script}_matrix", "text": text, "cons_class": cclass, "stack": kind,
                        "codepoints": " ".join(f"U+{ord(c):04X}" for c in text)}
                if script == "thai":
                    case["wtt_strict"] = wtt_strict_ok(text)
                out.append(case)
    return out


def hb_sara_am(tests_file, script):
    """Inputs of sara-am.tests for one script (the file tests Thai U+0E33 and Lao U+0EB3)."""
    block = range(0x0E00, 0x0E80) if script == "thai" else range(0x0E80, 0x0F00)
    seen, out = set(), []
    for line in tests_file.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        text = "".join(chr(int(u[2:], 16)) for u in line.split(";")[2].split(","))
        if text not in seen and all(ord(c) in block for c in text):
            seen.add(text)
            case = {"set": f"{script}_sara_am", "text": text, "cons_class": "base", "stack": "HarfBuzz sara-am.tests",
                    "codepoints": " ".join(f"U+{ord(c):04X}" for c in text)}
            if script == "thai":
                case["wtt_strict"] = wtt_strict_ok(text)
            out.append(case)
    return out


def wrap(paragraph, width):
    """Greedy split at spaces into lines of at most `width` characters (longer words stay whole)."""
    lines, cur = [], ""
    for word in paragraph.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}" if cur else word
    return lines + ([cur] if cur else [])


def real_text(files, fonts, per_article, width=60):
    """First `per_article` lines of each article that fit on one line and that every font can draw."""
    cmaps = [set(TTFont(f, fontNumber=0).getBestCmap()) for f in fonts]
    out, dropped = [], 0
    for f in files:
        page = json.loads(f.read_text(encoding="utf-8"))["query"]["pages"][0]
        taken = 0
        for para in page["extract"].splitlines():
            for line in wrap(para, width):
                if taken == per_article:
                    break
                # an unbreakable run longer than `width` could wrap differently per producer: skip it
                if len(line) <= width and all(ord(c) in cm for cm in cmaps for c in line if not c.isspace()):
                    out.append(line)
                    taken += 1
                else:
                    dropped += 1
    return out, dropped


def main():
    import sys
    sys.path.insert(0, str(ROOT.parent / "lib"))
    from produce import FONTS  # local import: produce imports nothing from here
    CASES.mkdir(exist_ok=True)
    sets = {
        "thai_matrix": matrix("thai", THAI_CONSONANTS, THAI_STACKS),
        "thai_sara_am": hb_sara_am(ROOT / "realtext/hb-sara-am.tests", "thai"),
        "lao_matrix": matrix("lao", LAO_CONSONANTS, LAO_STACKS),
        "lao_sara_am": hb_sara_am(ROOT / "realtext/hb-sara-am.tests", "lao"),
    }
    th_fonts = [FONTS[k].file for k in ("NotoSansThai", "THSarabunNew", "Kinnari", "Niramit", "Sarabun")]
    lo_fonts = [FONTS[k].file for k in ("NotoSansLao", "LaoSangamMN")]
    for script, fonts in (("thai", th_fonts), ("lao", lo_fonts)):
        known = {c["text"] for c in sets[f"{script}_matrix"]}
        sets[f"{script}_sara_am"] = [c for c in sets[f"{script}_sara_am"] if c["text"] not in known]
        cmaps = [set(TTFont(f, fontNumber=0).getBestCmap()) for f in fonts]
        for name in (f"{script}_matrix", f"{script}_sara_am"):
            drawable = [c for c in sets[name] if all(ord(ch) in cm for cm in cmaps for ch in c["text"])]
            if len(drawable) < len(sets[name]):
                print(f"{name}: dropped {len(sets[name]) - len(drawable)} case(s) a font cannot draw")
            sets[name] = drawable
    for name, cases in sets.items():
        for i, c in enumerate(cases):
            c["id"] = f"{name}-{i:03d}"
        (CASES / f"{name}.json").write_text(json.dumps(cases, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{name}: {len(cases)} cases")

    for lang, fonts, n in (("th", th_fonts, 40), ("lo", lo_fonts, 40)):
        files = sorted((ROOT / "realtext").glob(f"{lang}-*.json"))
        lines, dropped = real_text(files, fonts, n)
        (ROOT / f"real_{lang}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"real_{lang}.txt: {len(lines)} lines from {len(files)} articles "
              f"({dropped} lines skipped: too long, or a font lacks a character)")


if __name__ == "__main__":
    main()
