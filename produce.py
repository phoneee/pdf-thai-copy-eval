#!/usr/bin/env python3
"""Render each font's corpus with every producer, one PDF per (producer, font).

Layout is the same everywhere: 900x1000pt page, 40pt margin, 16pt text,
one corpus line per output line. Output: out/<producer>/<font>.pdf
"""
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"


class Font(NamedTuple):
    file: str
    family: str  # family name as the font reports it
    corpus: Path
    script: str  # fontspec Script=
    lang: str  # BCP 47, for typst/HTML/ODF

    def lines(self):
        return [l for l in self.corpus.read_text(encoding="utf-8").splitlines() if l]


UF = os.environ.get("USER_FONTS", os.path.expanduser("~/Library/Fonts"))  # fonts not redistributable here
TH = ROOT / "corpus.txt"
FONTS = {
    "NotoSansThai": Font(f"{UF}/NotoSansThai-Regular.ttf", "Noto Sans Thai", TH, "Thai", "th"),
    "THSarabunNew": Font(f"{UF}/THSarabunNew.ttf", "TH Sarabun New", TH, "Thai", "th"),
    "Kinnari": Font(f"{UF}/Kinnari.otf", "Kinnari", TH, "Thai", "th"),
    # the two fonts from the third-party report on krilla#411 (google/fonts, OFL)
    "Niramit": Font(str(ROOT / "fonts/Niramit-Regular.ttf"), "Niramit", TH, "Thai", "th"),
    "Sarabun": Font(str(ROOT / "fonts/Sarabun-Regular.ttf"), "Sarabun", TH, "Thai", "th"),
    # other scripts named in typst#8767 / krilla#411 (DIN 91379 Latin, Khmer, Devanagari)
    "LibertinusSerif": Font(f"{UF}/LibertinusSerif-Regular.otf", "Libertinus Serif",
                            ROOT / "corpus_latin.txt", "Latin", "de"),
    "NotoSerifDevanagari": Font(f"{UF}/NotoSerifDevanagari-VF.ttf", "Noto Serif Devanagari",
                                ROOT / "corpus_deva.txt", "Devanagari", "hi"),
    "KhmerSangamMN": Font("/System/Library/Fonts/Supplemental/Khmer Sangam MN.ttf", "Khmer Sangam MN",
                          ROOT / "corpus_khmer.txt", "Khmer", "km"),
    # Lao: same shaper as Thai in HarfBuzz, has its own SARA AM (U+0EB3)
    "NotoSansLao": Font(str(ROOT / "fonts/NotoSansLao-Regular.ttf"), "Noto Sans Lao",
                        ROOT / "corpus_lao.txt", "Lao", "lo"),
    "LaoSangamMN": Font("/System/Library/Fonts/Supplemental/Lao Sangam MN.ttf", "Lao Sangam MN",
                        ROOT / "corpus_lao.txt", "Lao", "lo"),
}
COUNTRY = {"th": "TH", "lo": "LA", "de": "DE", "hi": "IN", "km": "KH"}

SCRATCH = Path(os.environ.get("EVAL_SCRATCH", tempfile.gettempdir()))
KRILLA_BINS = {
    "krilla-upstream": SCRATCH / "target-up/release/examples/copy_eval",
    "krilla-0.8.2": SCRATCH / "target-082/release/examples/copy_eval",  # latest release, tag krilla-v0.8.2
    "krilla-fork": SCRATCH / "target-fork/release/examples/copy_eval",
}
SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
QUARTZ = ROOT / "producers/quartz/quartz_pdf"


def run(cmd, cwd=None, env=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed ({r.returncode}):\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return r


TEX_SPECIAL = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#", "$": r"\$", "%": r"\%",
               "&": r"\&", "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def tex_escape(line):
    return "".join(TEX_SPECIAL.get(c, c) for c in line)


def tex_source(font, renderer=None, actualtext=False):
    p = Path(font.file)
    # TeXOff: keep ' and -- as typed (fontspec's default TeX ligatures would curl/merge them)
    opts = [f"Path={p.parent}/", f"Script={font.script}", "Ligatures=TeXOff"]
    if renderer:
        opts.append(f"Renderer={renderer}")
    body = "\n".join(f"{tex_escape(l)}\\par" for l in font.lines())
    pre = "\\XeTeXgenerateactualtext=1\n" if actualtext else ""
    return (
        "\\documentclass{article}\n"
        "\\usepackage[paperwidth=900bp,paperheight=1000bp,margin=40bp]{geometry}\n"
        "\\usepackage{fontspec}\n"
        f"\\setmainfont{{{p.name}}}[{','.join(opts)}]\n"
        "\\pagestyle{empty}\\setlength{\\parindent}{0pt}\\setlength{\\parskip}{0pt}\n"
        f"{pre}\\begin{{document}}\\raggedright\\fontsize{{16bp}}{{36bp}}\\selectfont\n{body}\n\\end{{document}}\n"
    )


def produce_tex(engine, src, out):
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "doc.tex").write_text(src, encoding="utf-8")
        run([engine, "-interaction=nonstopmode", "-halt-on-error", "doc.tex"], cwd=d)
        shutil.copy(Path(d) / "doc.pdf", out)


def produce_typst(font, out, standard=None):
    """standard: a typst --pdf-standard value (e.g. a-2u, ua-1); PDF/UA needs a title."""
    with tempfile.TemporaryDirectory() as d:
        fdir = Path(d) / "fonts"
        fdir.mkdir()
        shutil.copy(font.file, fdir)
        # string literals, not markup: real text may contain #, *, _, " (smart quotes in markup)
        lines = "".join(f"#{json.dumps(l, ensure_ascii=False)} \\\n" for l in font.lines())
        (Path(d) / "doc.typ").write_text(
            ('#set document(title: "copy test")\n' if standard else "") +
            "#set page(width: 900pt, height: 1000pt, margin: 40pt)\n"
            f'#set text(font: "{font.family}", size: 16pt, lang: "{font.lang}")\n'
            "#set par(leading: 20pt)\n" + lines,
            encoding="utf-8",
        )
        std = ["--pdf-standard", standard] if standard else []
        run(["typst", "compile", "--ignore-system-fonts", "--font-path", str(fdir), *std, "doc.typ", str(out)], cwd=d)


def libreoffice_fodt(font):
    paras = "\n".join(f"<text:p>{html.escape(l)}</text:p>" for l in font.lines())
    fam = html.escape(font.family)
    fodt = f"""<?xml version="1.0" encoding="UTF-8"?>
<office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.text">
 <office:font-face-decls><style:font-face style:name="F" svg:font-family="'{fam}'"/></office:font-face-decls>
 <office:styles>
  <style:default-style style:family="paragraph">
   <style:paragraph-properties fo:line-height="36pt"/>
   <style:text-properties style:font-name="F" fo:font-size="16pt" style:font-name-asian="F" style:font-size-asian="16pt" style:font-name-complex="F" style:font-size-complex="16pt" fo:language="{font.lang}" fo:country="{COUNTRY[font.lang]}" style:language-complex="{font.lang}" style:country-complex="{COUNTRY[font.lang]}"/>
  </style:default-style>
 </office:styles>
 <office:automatic-styles>
  <style:page-layout style:name="pm1"><style:page-layout-properties fo:page-width="900pt" fo:page-height="1000pt" fo:margin-top="40pt" fo:margin-bottom="40pt" fo:margin-left="40pt" fo:margin-right="40pt"/></style:page-layout>
 </office:automatic-styles>
 <office:master-styles><style:master-page style:name="Standard" style:page-layout-name="pm1"/></office:master-styles>
 <office:body><office:text>
{paras}
 </office:text></office:body>
</office:document>
"""
    return fodt


def produce_libreoffice(font, out):
    produce_libreoffice_batch(font, [(libreoffice_fodt(font), out)])


def produce_libreoffice_batch(font, jobs):
    """jobs: [(fodt source, out path)]; one soffice process converts them all."""
    with tempfile.TemporaryDirectory() as d:
        names = []
        for i, (fodt, _) in enumerate(jobs):
            names.append(f"doc{i}.fodt")
            (Path(d) / names[-1]).write_text(fodt, encoding="utf-8")
        # make non-installed fonts visible through the profile's user font dir
        (Path(d) / "profile/user/fonts").mkdir(parents=True)
        shutil.copy(font.file, Path(d) / "profile/user/fonts")
        # The default headless VCL backend on macOS cannot see system fonts and
        # silently falls back to bundled Latin fonts; the osx backend is what the GUI uses.
        run([SOFFICE, f"-env:UserInstallation=file://{d}/profile", "--headless",
             "--convert-to", "pdf", "--outdir", d, *names], cwd=d,
            env={**os.environ, "SAL_USE_VCLPLUGIN": "osx"})
        for name, (_, out) in zip(names, jobs):
            shutil.copy(Path(d) / name.replace(".fodt", ".pdf"), out)


def produce_chrome(font, out):
    divs = "\n".join(f"<div>{html.escape(l)}</div>" for l in font.lines())
    page = f"""<!doctype html><html lang="{font.lang}"><meta charset="utf-8"><style>
@font-face {{ font-family: T; src: url("{Path(font.file).as_uri()}"); }}
@page {{ size: 900pt 1000pt; margin: 40pt; }}
body {{ margin: 0; font-family: T; font-size: 16pt; line-height: 36pt; white-space: pre; }}
</style><body>
{divs}
</body></html>"""
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "doc.html"
        src.write_text(page, encoding="utf-8")
        run([CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
             "--no-pdf-header-footer", f"--user-data-dir={d}/chrome", f"--print-to-pdf={out}", src.as_uri()])


def producers():
    """name -> fn(Font, out_path)"""
    p = {}
    for name, binpath in KRILLA_BINS.items():
        p[name] = lambda f, o, b=binpath: run([str(b), str(o), f.file, str(f.corpus)])
    p["typst-0.15.1"] = produce_typst
    p["xelatex"] = lambda f, o: produce_tex("xelatex", tex_source(f), o)
    p["xelatex-actualtext"] = lambda f, o: produce_tex("xelatex", tex_source(f, actualtext=True), o)
    p["lualatex-node"] = lambda f, o: produce_tex("lualatex", tex_source(f, "Node"), o)
    p["lualatex-harf"] = lambda f, o: produce_tex("lualatex", tex_source(f, "HarfBuzz"), o)
    p["libreoffice"] = produce_libreoffice
    p["chrome"] = produce_chrome
    p["quartz"] = lambda f, o: run([str(QUARTZ), str(o), f.file, str(f.corpus)])
    return p


def main(only=None):
    failures = []
    for name, fn in producers().items():
        if only and name not in only:
            continue
        (OUT / name).mkdir(parents=True, exist_ok=True)
        for key in FONTS:
            out = OUT / name / f"{key}.pdf"
            try:
                fn(FONTS[key], out)
                print(f"ok   {name:20} {key}")
            except Exception as e:  # report and keep going; a missing cell is visible in the matrix
                failures.append((name, key, str(e)))
                print(f"FAIL {name:20} {key}: {str(e)[:300]}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:]) or None))
