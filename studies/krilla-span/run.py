#!/usr/bin/env python3
"""Does keeping the /ActualText span around clusters that the fork maps glyph by glyph help or hurt?

Producers (builds.json): krilla main, the old fork (drops the span around alias-CID clusters) and
the current branch (keeps it). Readers: Preview, pdf.js, PDFium, poppler, MuPDF, pypdf.

  make krilla-span     (or: python studies/krilla-span/run.py)

Writes a new run: runs/<id>/run.json, pdf/*.pdf and results.json. The exploratory variants measured
before the branch was rebased (span kept except around alias clusters, etc.) are in
legacy-results.json; the current branch equals the variant that was chosen.
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
import builds  # noqa: E402
import extract  # noqa: E402
import produce  # noqa: E402
import runinfo  # noqa: E402
from paths import CORPUS, FONT_DIR, SYSTEM_FONTS, USER_FONTS  # noqa: E402

UF, SF = USER_FONTS, SYSTEM_FONTS
PRODS = {"main": "krilla-main", "branch-old": "krilla-fork-old", "branch": "krilla-branch"}  # label -> build
DEMO = CORPUS / "demo.txt"
POPPLER = ["ที่นั้น ด้วยเหตุนี้ นั้น"]
SETS = [  # (name, font file, lines)
    ("poppler-case NotoSansThai", f"{UF}/NotoSansThai-Regular.ttf", POPPLER),
    ("poppler-case Sarabun", str(FONT_DIR / "Sarabun-Regular.ttf"), POPPLER),
    ("demo Sarabun", str(FONT_DIR / "Sarabun-Regular.ttf"), None),
    ("demo NotoSansThai", f"{UF}/NotoSansThai-Regular.ttf", None),
    ("thai Sarabun", str(FONT_DIR / "Sarabun-Regular.ttf"), CORPUS / "thai.txt"),
    ("thai NotoSansThai", f"{UF}/NotoSansThai-Regular.ttf", CORPUS / "thai.txt"),
    ("thai Niramit", str(FONT_DIR / "Niramit-Regular.ttf"), CORPUS / "thai.txt"),
    ("thai Kinnari", f"{UF}/Kinnari.otf", CORPUS / "thai.txt"),
    ("thai NotoSerifThai", f"{UF}/NotoSerifThai-VF.ttf", CORPUS / "thai.txt"),
    ("lao NotoSansLao", str(FONT_DIR / "NotoSansLao-Regular.ttf"), CORPUS / "lao.txt"),
    ("lao LaoSangamMN", f"{SF}/Lao Sangam MN.ttf", CORPUS / "lao.txt"),
    ("deva NotoSerifDevanagari", f"{UF}/NotoSerifDevanagari-VF.ttf", CORPUS / "deva.txt"),
    ("khmer KhmerSangamMN", f"{SF}/Khmer Sangam MN.ttf", CORPUS / "khmer.txt"),
    ("bengali NotoSerifBengali", str(FONT_DIR / "NotoSerifBengali-Regular.ttf"), CORPUS / "bengali.txt"),
    ("myanmar MyanmarSangamMN", f"{SF}/Myanmar Sangam MN.ttc", CORPUS / "myanmar.txt"),
]
READERS = {"Preview": extract.pdfkit, "pdf.js": extract.pdfjs, "PDFium": extract.pdfium,
           "poppler": extract.poppler, "MuPDF": extract.mupdf, "pypdf": extract.pypdf}


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def main():
    run = runinfo.new_run("krilla-span", PRODS.values())
    out = run / "pdf"
    out.mkdir(exist_ok=True)
    rows = []
    for name, font, src in SETS:
        if not Path(font).exists():
            print("missing font", font)
            continue
        lines = src if isinstance(src, list) else [
            l for l in (src or DEMO).read_text(encoding="utf-8").splitlines() if l.strip()]
        want = [norm(l) for l in lines]
        with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as t:
            t.write("\n".join(lines) + "\n")
        for prod, bin_ in PRODS.items():
            pdf = out / f"{name} - {prod}.pdf".replace(" ", "_")
            produce.run([str(builds.binary(bin_)), str(pdf), font, t.name])
            cell = {}
            for rd, fn in READERS.items():
                got = {norm(l) for l in fn(pdf).replace("\x0c", "\n").splitlines()}
                miss = [w for w in want if w not in got]
                cell[rd] = {"exact": len(want) - len(miss), "of": len(want), "miss": miss[:3]}
            rows.append({"set": name, "producer": prod, "readers": cell})
            print(f"{name:27} {prod:20}", " ".join(f"{k}:{v['exact']}/{v['of']}" for k, v in cell.items()), flush=True)
        os.unlink(t.name)
    (run / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
