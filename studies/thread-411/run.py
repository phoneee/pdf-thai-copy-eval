#!/usr/bin/env python3
"""Re-run the exact cases posted on krilla#411 against krilla main, the ToUnicode rewrite, the fork
(old and current) and the installed Typst, and read them with the readers that ship in apps.

  make thread-411     (or: python studies/thread-411/run.py)

Writes a new run: runs/<id>/run.json, <case>/*.pdf, <case>/*.png (page crops) and results.json.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf
from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
import analyze  # noqa: E402
import builds  # noqa: E402
import extract  # noqa: E402
import produce  # noqa: E402
import runinfo  # noqa: E402
import sim_perglyph  # noqa: E402
from paths import FONT_DIR, TOOLS, USER_FONTS  # noqa: E402

UF = USER_FONTS  # fonts that may not be redistributed are read where they are installed
BINS = {"krilla main": "krilla-main",  # label -> build in builds.json
        "fork": "krilla-fork-old",
        "fork, span kept": "krilla-branch"}
PDFJS = str(TOOLS / "extractors/pdfjs_text.mjs")
OUT = None  # set by build(): the run folder

FONTS = {  # key -> (file, family)
    "NotoSerifThai": (f"{UF}/NotoSerifThai-VF.ttf", "Noto Serif Thai"),
    "Kinnari": (f"{UF}/Kinnari.otf", "Kinnari"),
    "Niramit": (str(FONT_DIR / "Niramit-Regular.ttf"), "Niramit"),
    "Sarabun": (str(FONT_DIR / "Sarabun-Regular.ttf"), "Sarabun"),
    "NotoSansThai": (f"{UF}/NotoSansThai-Regular.ttf", "Noto Sans Thai"),
    # megacare-dev used IBM Plex Sans Thai; only the Looped cut is installed here
    "IBMPlexSansThaiLooped": (f"{UF}/IBMPlexSansThaiLooped-Regular.ttf", "IBM Plex Sans Thai Looped"),
}
for k, (f, _) in FONTS.items():  # sim_perglyph looks fonts up by key
    analyze.FONTS.setdefault(k, produce.Font(f, k, None, "Thai", "th"))

# The issue body: line 1 standalone sara aa, line 2 sara am (its sara aa glyph is the same glyph).
ISSUE = ["สา", "ตำ"]
# megacare-dev's comment: their Typst line, plus the Sarabun words they name.
MEGACARE = ["กซึ่งก กขึ้นก กสิ่งก กครั้งก", "กั้น ครั้ง"]

READERS = {  # name -> (function, app)
    "PDFKit": (extract.pdfkit, "Preview"),
    "pdf.js": (lambda p: extract._run(["node", PDFJS, str(p)]), "Firefox"),
    "PDFium": (extract.pdfium, "Chrome"),
    "poppler": (extract.poppler, "pdftotext"),
    "MuPDF": (extract.mupdf, "SumatraPDF, zathura"),
}


def krilla(build, lines, font, out):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as t:
        t.write("\n".join(lines) + "\n")
    try:
        produce.run([str(builds.binary(build)), str(out), FONTS[font][0], t.name])
    finally:
        os.unlink(t.name)


def typst(lines, font, out, standard=None):
    """megacare-dev's source: default page, `#set text(font: ..., lang: "th")`, one paragraph per line."""
    file, family = FONTS[font]
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "fonts").mkdir()
        shutil.copy(file, Path(d) / "fonts")
        head = '#set document(title: "copy test")\n' if standard else ""
        (Path(d) / "doc.typ").write_text(
            head + f'#set text(font: "{family}", lang: "th")\n' + "\n\n".join(lines) + "\n", encoding="utf-8")
        std = ["--pdf-standard", standard] if standard else []
        produce.run(["typst", "compile", "--ignore-system-fonts", "--font-path", "fonts", *std, "doc.typ", str(out)], cwd=d)


def rewrite(src, font):
    dst = src.with_name(src.stem + " + rewrite.pdf")
    sim_perglyph.simulate(src, dst, conservative=True, font_key=font)
    return dst


def crop(pdf):
    """PNG of the text area of page 1 at 3x, so the reply can show what the page looks like."""
    pix = pymupdf.open(pdf)[0].get_pixmap(dpi=216)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    box = ImageChops.difference(img, Image.new("RGB", img.size, "white")).getbbox()
    pad = 24
    img = img.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), box[2] + pad, box[3] + pad))
    png = pdf.with_suffix(".png")
    img.save(png)
    return png.name


def lines_of(text):
    return [l.strip() for l in text.replace("\x0c", "\n").splitlines() if l.strip()]


def read_all(pdf, source):
    res = {}
    for name, (fn, _) in READERS.items():
        got = lines_of(fn(pdf))
        res[name] = {"lines": got, "exact": [s in got for s in source]}
    return res


def build():
    global OUT
    OUT = runinfo.new_run("thread-411", BINS.values())
    jobs = []  # (case, label, producer, font, mode, source, pdf)
    d = OUT / "issue"
    d.mkdir(parents=True)
    for font in ["NotoSerifThai", "Kinnari", "Niramit", "Sarabun", "NotoSansThai"]:
        for prod, bin_ in BINS.items():
            pdf = d / f"{prod} - {font}.pdf"
            krilla(bin_, ISSUE, font, pdf)
            jobs.append(("issue", prod, font, "default", ISSUE, pdf))
        jobs.append(("issue", "krilla main + rewrite", font, "default", ISSUE,
                     rewrite(d / f"krilla main - {font}.pdf", font)))
    d = OUT / "megacare"
    d.mkdir(parents=True)
    for font in ["Niramit", "Sarabun", "NotoSansThai", "IBMPlexSansThaiLooped"]:
        for mode in ["default", "ua-1"]:
            pdf = d / f"Typst 0.15.1{'' if mode == 'default' else ' ' + mode} - {font}.pdf"
            typst(MEGACARE, font, pdf, None if mode == "default" else mode)
            jobs.append(("megacare", "Typst 0.15.1", font, mode, MEGACARE, pdf))
        pdf = d / f"Typst 0.15.1 - {font}.pdf"
        jobs.append(("megacare", "Typst 0.15.1 + rewrite", font, "default", MEGACARE, rewrite(pdf, font)))
        pdf = d / f"krilla main - {font}.pdf"
        krilla(BINS["krilla main"], MEGACARE, font, pdf)
        jobs.append(("megacare", "krilla main", font, "default", MEGACARE, pdf))
        jobs.append(("megacare", "krilla main + rewrite", font, "default", MEGACARE, rewrite(pdf, font)))
    rows = []
    for case, prod, font, mode, source, pdf in jobs:
        rows.append({"case": case, "producer": prod, "font": font, "mode": mode, "source": source,
                     "pdf": str(pdf.relative_to(OUT)), "png": crop(pdf), "readers": read_all(pdf, source)})
    (OUT / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return rows


def summary(rows):
    for r in rows:
        cells = "  ".join(f"{n}:{sum(v['exact'])}/{len(v['exact'])}" for n, v in r["readers"].items())
        print(f"{r['case']:8} {r['producer']:24} {r['font']:22} {r['mode']:7} {cells}")


if __name__ == "__main__":
    summary(build())
    sys.exit(0)
