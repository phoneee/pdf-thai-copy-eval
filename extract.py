#!/usr/bin/env python3
"""Extract text from every out/<producer>/<font>.pdf with every extractor.

Writes text/<extractor>/<producer>/<font>.txt (raw extractor output, UTF-8).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
TEXT = ROOT / "text"
GS = "/opt/homebrew/bin/gs"


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed: {r.stderr.decode(errors='replace')[-500:]}")
    return r.stdout.decode("utf-8")


def pdfkit(pdf):
    return _run([str(ROOT / "extractors/pdfkit_text"), str(pdf)])


def pdfjs(pdf):
    return _run(["node", str(ROOT / "extractors/pdfjs_text.mjs"), str(pdf)])


def poppler(pdf):
    return _run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"])


def ghostscript(pdf):
    return _run([GS, "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=txtwrite", "-sOutputFile=-", str(pdf)])


def mupdf(pdf):
    import pymupdf
    with pymupdf.open(pdf) as doc:
        return "\n".join(page.get_text() for page in doc)


def pdfium(pdf):
    import pypdfium2 as pdfium_mod
    doc = pdfium_mod.PdfDocument(str(pdf))
    try:
        return "\n".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
    finally:
        doc.close()


def pdfminer(pdf):
    from pdfminer.high_level import extract_text
    return extract_text(str(pdf))


def pypdf(pdf):
    from pypdf import PdfReader
    return "\n".join(p.extract_text() or "" for p in PdfReader(str(pdf)).pages)


EXTRACTORS = {  # name -> (fn, what ships it)
    "PDFKit": (pdfkit, "Apple Preview, Safari"),
    "pdf.js": (pdfjs, "Firefox"),
    "PDFium": (pdfium, "Chrome, Edge"),
    "poppler": (poppler, "Evince, Okular, pdftotext"),
    "MuPDF": (mupdf, "SumatraPDF, zathura, PyMuPDF"),
    "Ghostscript": (ghostscript, "gs txtwrite"),
    "pdfminer": (pdfminer, "pdfminer.six (Python pipelines)"),
    "pypdf": (pypdf, "pypdf (Python pipelines)"),
}


def main():
    failures = 0
    for pdf in sorted(OUT.glob("*/*.pdf")):
        producer, font = pdf.parent.name, pdf.stem
        for name, (fn, _) in EXTRACTORS.items():
            dst = TEXT / name / producer / f"{font}.txt"
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                dst.write_text(fn(pdf), encoding="utf-8")
            except Exception as e:  # an extractor crash is a result too; record it
                failures += 1
                dst.write_text("", encoding="utf-8")
                print(f"FAIL {name} {producer}/{font}: {e}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
