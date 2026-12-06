#!/usr/bin/env python3
"""Does keeping the /ActualText span on clusters the dup-CID branch already maps per glyph help or hurt?

Producers (copy_eval example builds): krilla main, the branch (feat/complex-script-copy 9766875) and the
branch with the span always kept (krilla-span: group.rs keeps the span, aliased clusters get it too).

  EVAL_SCRATCH=... .venv/bin/python evidence/krilla-span/check.py
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import extract  # noqa: E402
import produce  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRATCH = Path(os.environ["EVAL_SCRATCH"])
UF = os.environ.get("USER_FONTS", os.path.expanduser("~/Library/Fonts"))  # fonts not redistributable here
SF = "/System/Library/Fonts/Supplemental"
PRODS = {
    "main": SCRATCH / "target-up/release/examples/copy_eval",
    "branch": SCRATCH / "target-fork/release/examples/copy_eval",
    "branch+span": SCRATCH / "target-span/release/examples/copy_eval",
    # span kept everywhere except aliased (SARA AM) clusters, which MuPDF 1.28.6 doubles inside a span
    "branch+span-noalias": SCRATCH / "target-span2/release/examples/copy_eval",
    # the committed-candidate change on the working tree (group.rs refactor + aliased span)
    "branch-final": SCRATCH / "target-final/release/examples/copy_eval",
    # branch complex-script-copy (f200a92, e36138f) on krilla main b34af92
    "new-branch": SCRATCH / "target-newrel/release/examples/copy_eval",
}
DEMO = ROOT / "screenshots/demo.txt"
POPPLER = ["ที่นั้น ด้วยเหตุนี้ นั้น"]
SETS = [  # (name, font file, lines)
    ("poppler-case NotoSansThai", f"{UF}/NotoSansThai-Regular.ttf", POPPLER),
    ("poppler-case Sarabun", str(ROOT / "fonts/Sarabun-Regular.ttf"), POPPLER),
    ("demo Sarabun", str(ROOT / "fonts/Sarabun-Regular.ttf"), None),
    ("demo NotoSansThai", f"{UF}/NotoSansThai-Regular.ttf", None),
    ("thai Sarabun", str(ROOT / "fonts/Sarabun-Regular.ttf"), ROOT / "corpus.txt"),
    ("thai NotoSansThai", f"{UF}/NotoSansThai-Regular.ttf", ROOT / "corpus.txt"),
    ("thai Niramit", str(ROOT / "fonts/Niramit-Regular.ttf"), ROOT / "corpus.txt"),
    ("thai Kinnari", f"{UF}/Kinnari.otf", ROOT / "corpus.txt"),
    ("thai NotoSerifThai", f"{UF}/NotoSerifThai-VF.ttf", ROOT / "corpus.txt"),
    ("lao NotoSansLao", str(ROOT / "fonts/NotoSansLao-Regular.ttf"), ROOT / "corpus_lao.txt"),
    ("lao LaoSangamMN", f"{SF}/Lao Sangam MN.ttf", ROOT / "corpus_lao.txt"),
    ("deva NotoSerifDevanagari", f"{UF}/NotoSerifDevanagari-VF.ttf", ROOT / "corpus_deva.txt"),
    ("khmer KhmerSangamMN", f"{SF}/Khmer Sangam MN.ttf", ROOT / "corpus_khmer.txt"),
    ("bengali NotoSerifBengali", str(ROOT / "fonts/NotoSerifBengali-Regular.ttf"), ROOT / "corpus_bn.txt"),
    ("myanmar MyanmarSangamMN", f"{SF}/Myanmar Sangam MN.ttc", ROOT / "corpus_my.txt"),
]
READERS = {"Preview": extract.pdfkit, "pdf.js": extract.pdfjs, "PDFium": extract.pdfium,
           "poppler": extract.poppler, "MuPDF": extract.mupdf, "pypdf": extract.pypdf}


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def main():
    out = HERE / "pdf"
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
            produce.run([str(bin_), str(pdf), font, t.name])
            cell = {}
            for rd, fn in READERS.items():
                got = {norm(l) for l in fn(pdf).replace("\x0c", "\n").splitlines()}
                miss = [w for w in want if w not in got]
                cell[rd] = {"exact": len(want) - len(miss), "of": len(want), "miss": miss[:3]}
            rows.append({"set": name, "producer": prod, "readers": cell})
            print(f"{name:27} {prod:20}", " ".join(f"{k}:{v['exact']}/{v['of']}" for k, v in cell.items()), flush=True)
        os.unlink(t.name)
    (HERE / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
