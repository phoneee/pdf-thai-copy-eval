#!/usr/bin/env python3
"""Run the cases that people reported on typst#4225, #7610, #8767 and krilla#411 through two Typst
builds (main, and main with each cluster kept in one text item) and read every PDF with eight readers.

  make typst-4225     (or: python studies/typst-4225/run.py)

Both Typst builds come from builds.json (typst-main, typst-main-patch). Fonts: fonts/ only.
Writes a new run: runs/<id>/run.json, cases/*.typ|pdf, results.json and results.md (the same as tables).
`run.py --md runs/<id>` rewrites results.md from an existing results.json.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
import analyze  # noqa: E402
import builds  # noqa: E402
import extract  # noqa: E402
import produce  # noqa: E402
import runinfo  # noqa: E402
import sim_perglyph  # noqa: E402
from paths import CORPUS, FONT_DIR  # noqa: E402

BUILDS = {"main": "typst-main", "patch": "typst-main-patch"}  # label -> build in builds.json
FONT_DIRS = [str(FONT_DIR)]

DIN = [l for l in (CORPUS / "din91379.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
# (id, source, lang, font or None for Typst's default, pdf standard or None, lines)
CASES = [
    ("4225-op-devanagari", "typst#4225 OP (Siddhanta not free; Noto Sans Devanagari)", "hi", "Noto Sans Devanagari", None,
     ["आ रु॒क्मैरा यु॒धा नर॑ ऋ॒ष्वा ऋ॒ष्टीर॑सृक्षत ।", "अन्वे॑नाँ॒ अह॑ वि॒द्युतो॑ म॒रुतो॒ जज्झ॑तीरिव भा॒नुर॑र्त॒ त्मना॑ दि॒वः ॥"]),
    # Typst turns the reporter's straight quotes into «» for Arabic, so that is the expected text.
    ("4225-amiri", "typst#4225 Waelwindows", "ar", "Amiri", None, ["نسبة إلى «صحيفة» مفرد"]),
    ("4225-scheherazade", "typst#4225 Waelwindows", "ar", "Scheherazade New", None, ["نسبة إلى «صحيفة» مفرد"]),
    ("4225-bengali-ua1", "typst#4225 EdgeGreg", "bn", "Noto Sans Bengali", "ua-1", ["শিক্ষার্থীর নাম"]),
    ("4225-naskh-ua1", "typst#4225 EdgeGreg", "ar", "Noto Naskh Arabic", "ua-1", ["اسم الطالب"]),
    ("4225-nastaliq-ua1", "typst#4225 EdgeGreg", "ur", "Noto Nastaliq Urdu", "ua-1", ["طالب علم کا نام"]),
    ("4225-persian-ua1", "typst#4225 EdgeGreg", "fa", "Noto Naskh Arabic", "ua-1", ["نام دانش‌آموز"]),
    ("4225-plex-arabic-a2a", "typst#4225 haazeem", "ar", "IBM Plex Sans Arabic", "a-2a",
     ["الإدارة المالية في 11 مهمة غير مسجّل"]),
    ("4225-khmer", "typst#4225 / krilla#425 Sovichea", "km", "Noto Sans Khmer", None, ["ព្រះរាជាណាចក្រកម្ពុជា", "ម្ពុ ស្ត្រី"]),
    ("8767-din91379", "typst#8767 vk-github18", "de", None, None, DIN),
    ("8767-monegasque", "typst#8767 jeanm", "fr", None, None, ["Niculi̍n sü̍bitu"]),
    ("7610-thai-notosans", "typst#7610 FUNCTIAL", "th", "Noto Sans Thai", None,
     ["ไนท์คอลัมนิสต์ เพรสพิซซ่าฟาสต์ฟู้ด เปปเปอร์มินต์เซอร์ไพรส์เกสต์เฮาส์ขั้นตอน"]),
    ("7610-thai-sarabun", "typst#7610 FUNCTIAL", "th", "Sarabun", None,
     ["ไนท์คอลัมนิสต์ เพรสพิซซ่าฟาสต์ฟู้ด เปปเปอร์มินต์เซอร์ไพรส์เกสต์เฮาส์ขั้นตอน"]),
    ("411-megacare-niramit", "krilla#411 megacare-dev", "th", "Niramit", None, ["กซึ่งก กขึ้นก กสิ่งก กครั้งก", "กั้น ครั้ง"]),
    ("411-megacare-sarabun", "krilla#411 megacare-dev", "th", "Sarabun", None, ["กซึ่งก กขึ้นก กสิ่งก กครั้งก", "กั้น ครั้ง"]),
    ("411-megacare-notosans", "krilla#411 megacare-dev", "th", "Noto Sans Thai", None, ["กซึ่งก กขึ้นก กสิ่งก กครั้งก", "กั้น ครั้ง"]),
    ("411-megacare-sarabun-ua1", "krilla#411 megacare-dev", "th", "Sarabun", "ua-1", ["กซึ่งก กขึ้นก กสิ่งก กครั้งก", "กั้น ครั้ง"]),
]

READERS = {
    "Preview": extract.pdfkit, "pdf.js": extract.pdfjs, "PDFium": extract.pdfium,
    "poppler": extract.poppler,
    "poppler-raw": lambda p: extract._run(["pdftotext", "-raw", "-enc", "UTF-8", str(p), "-"]),
    "MuPDF": extract.mupdf, "pypdf": extract.pypdf, "pdfminer": extract.pdfminer,
}
BIDI = re.compile("[‎‏‪-‮⁦-⁩]")


def norm(s):
    return re.sub(r"\s+", " ", BIDI.sub("", s)).strip()


def font_file(family):
    from fontTools.ttLib import TTFont
    for d in FONT_DIRS:
        for f in Path(d).glob("*.[ot]tf"):
            if TTFont(f, lazy=True)["name"].getBestFamilyName() == family:
                return str(f)
    raise SystemExit(f"font not found: {family}")


def cer(want, got):
    """Character error rate of the whole extracted text against the source (Levenshtein / len)."""
    a, b = " ".join(want), " ".join(got)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return round(prev[-1] / max(len(a), 1), 3)


def compile_(build, case, typ, pdf):
    cid, _, lang, font, std, _ = case
    args = [str(builds.binary(BUILDS[build])), "compile", "--ignore-system-fonts"]
    for d in FONT_DIRS:
        args += ["--font-path", d]
    if std:
        args += ["--pdf-standard", std]
    r = subprocess.run(args + [str(typ), str(pdf)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"{build} {cid}: {r.stderr}")


def main():
    run = runinfo.new_run("typst-4225", BUILDS.values())
    OUT = run / "cases"
    OUT.mkdir(exist_ok=True)
    rows = []
    for case in CASES:
        cid, source, lang, font, std, lines = case
        head = '#set document(title: "repro")\n' if std else ""
        head += "#set page(width: auto, height: auto, margin: 1cm)\n"
        head += f'#set text(lang: "{lang}"' + (f', font: "{font}", fallback: false' if font else "") + ")\n"
        typ = OUT / f"{cid}.typ"
        typ.write_text(head + "\n\n".join(l.replace("«", "\"").replace("»", "\"") for l in lines) + "\n", encoding="utf-8")
        want = [norm(l) for l in lines]
        variants = []
        for build in BUILDS:
            pdf = OUT / f"{cid}-{build}.pdf"
            compile_(build, case, typ, pdf)
            variants.append((build, pdf))
            # The krilla ToUnicode rewrite (sim_perglyph) is only validated for Thai.
            if lang == "th":
                analyze.FONTS.setdefault(font, produce.Font(font_file(font), font, None, "Thai", "th"))
                dst = OUT / f"{cid}-{build}+rewrite.pdf"
                sim_perglyph.simulate(pdf, dst, conservative=True, font_key=font)
                variants.append((f"{build}+rewrite", dst))
        for build, pdf in variants:
            res = {}
            for rd, fn in READERS.items():
                got = [norm(l) for l in fn(pdf).replace("\x0c", "\n").splitlines() if l.strip()]
                ok = sum(w in got for w in want)
                res[rd] = {"exact": ok, "of": len(want), "cer": cer(want, got), "got": got[: len(want) + 2]}
            rows.append({"case": cid, "source": source, "font": font or "default", "standard": std,
                         "build": build, "readers": res})
            print(f"{cid:26} {build:13}", " ".join(f"{k}:{v['exact']}/{v['of']},{v['cer']:.2f}" for k, v in res.items()), flush=True)
    (run / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    write_md(run, rows)


def write_md(run, rows):
    """results.md: per case, lines copied exactly with each build, main -> patch per reader."""
    by = {}
    for r in rows:
        by.setdefault(r["case"], {})[r["build"]] = r
    out = [f"# typst-4225 results, run {run.name}", "",
           "Lines copied exactly, out of the lines in the case. `main` → `patch` (cluster kept in one text item).",
           "Preview and pypdf read only ToUnicode; `+rewrite` (Thai only) adds the krilla ToUnicode fix on top.", "",
           "| Case | Reported in | Font | " + " | ".join(READERS) + " |",
           "|---|---|---|" + "---|" * len(READERS)]
    for cid, b in by.items():
        m = b["main"]
        font = m["font"] + (f" ({m['standard']})" if m["standard"] else "")
        for tag, a, z in [("", "main", "patch"), (" +rewrite", "main+rewrite", "patch+rewrite")]:
            if a not in b:
                continue
            cells = [f"{b[a]['readers'][k]['exact']} → {b[z]['readers'][k]['exact']} of {b[a]['readers'][k]['of']}" for k in READERS]
            out.append(f"| {cid}{tag} | {m['source']} | {font} | " + " | ".join(cells) + " |")
    out += ["", "What each reader copied is in results.json (`got`)."]
    (run / "results.md").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--md"]:
        run = Path(sys.argv[2])
        write_md(run, json.loads((run / "results.json").read_text(encoding="utf-8")))
    else:
        main()
