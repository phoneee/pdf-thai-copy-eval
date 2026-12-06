"""Minimal MuPDF ActualText repro, no krilla involved: two glyphs inside an /ActualText of 3 characters.

ascii.pdf  ActualText "abc", glyphs a c, no ToUnicode           -> each character once
thai.pdf   ActualText "กขค", glyphs mapped to ก ค (end matches) -> MuPDF 1.28.6: "กขคค"
thai2.pdf  ActualText "กขค", glyphs mapped to ก ข (no end match) -> "กขค"

Cause: do_extract_within_actualtext (source/fitz/stext-device.c) bounds the flush of the unmatched
middle with strlen() of the UTF-8 rest, a byte count, so for non-ASCII text the part already matched
at the end is flushed and then sent again.

Usage: python studies/readers/mupdf_repro.py [out-dir]   (default: studies/readers/mupdf-repro/)
"""
import sys
from pathlib import Path
import pikepdf, pymupdf

def make(path, actual, tounicode):
    pdf = pikepdf.new()
    font = pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1, BaseFont=pikepdf.Name.Helvetica)
    if tounicode:
        body = "".join(f"<{ord(k):02X}> <{v.encode('utf-16-be').hex().upper()}>\n" for k, v in tounicode.items())
        cmap = (f"/CIDInit /ProcSet findresource begin 12 dict begin begincmap\n/CMapName /X def /CMapType 2 def\n"
                f"1 begincodespacerange <00> <FF> endcodespacerange\n{len(tounicode)} beginbfchar\n{body}endbfchar\n"
                "endcmap CMapName currentdict /CMap defineresource pop end end\n")
        font.ToUnicode = pikepdf.Stream(pdf, cmap.encode())
    at = "<FEFF" + actual.encode("utf-16-be").hex().upper() + ">"
    content = f"BT /F1 24 Tf 72 700 Td /Span <</ActualText {at}>> BDC (ac) Tj EMC ET".encode()
    page = pdf.add_blank_page(page_size=(612, 792))
    page.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
    page.Contents = pikepdf.Stream(pdf, content)
    pdf.save(path)
    return pymupdf.open(path)[0].get_text().strip()

d = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "mupdf-repro"
d.mkdir(parents=True, exist_ok=True)
print("MuPDF", pymupdf.mupdf_version)
print("ascii: ActualText 'abc', glyphs a c          ->", repr(make(f"{d}/ascii.pdf", "abc", None)))
print("thai:  ActualText 'กขค', glyphs ToUnicode ก ค ->", repr(make(f"{d}/thai.pdf", "กขค", {"a": "ก", "c": "ค"})))
print("thai2: ActualText 'กขค', glyphs ToUnicode ก ข ->", repr(make(f"{d}/thai2.pdf", "กขค", {"a": "ก", "c": "ข"})))
