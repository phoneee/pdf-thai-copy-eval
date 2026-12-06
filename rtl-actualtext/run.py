#!/usr/bin/env python3
"""Arabic-script ligatures copy reversed (في -> يف). Test three ways to fix it, by rewriting the
Typst PDFs from the typst-4225 study.

krilla draws a right-to-left run in visual order inside `/ReversedChars` marked content, and gives
a ligature glyph its text in logical order (ToUnicode في). Readers that apply `/ReversedChars`
reverse the whole run, the letters inside the ligature too. Variants:

  as-is       the PDF as Typst made it
  glyph-at    each multi-letter glyph inside /ReversedChars wrapped in its own /ActualText
  run-at      each /ReversedChars run replaced by one /ActualText with the run in logical order
  rev-entry   multi-letter right-to-left ToUnicode entries written in reverse (what a literal
              reading of PDF 1.7 § 14.8.2.3.3 asks for), content unchanged

  make rtl-actualtext     (after make typst-4225)

Writes results/: run.json, pdf/<case>-<build>-<variant>.pdf, results.json and results.md.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pikepdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import runinfo  # noqa: E402
from paths import ROOT  # noqa: E402

spec = importlib.util.spec_from_file_location("typst4225", ROOT / "typst-4225" / "run.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)  # its CASES, READERS and norm(); main() is not run

SRC = runinfo.current("typst-4225")
RTL_LANGS = {"ar", "fa", "ur"}
RTL = re.compile("[֐-ࣿיִ-﷿ﹰ-﻿]")
VARIANTS = ["as-is", "glyph-at", "run-at", "rev-entry"]


def tounicode(font):
    """code (bytes) -> text, from a ToUnicode CMap's bfchar and bfrange sections."""
    out = {}
    s = font["/ToUnicode"].read_bytes().decode("latin-1")
    for block in re.findall(r"beginbfchar(.*?)endbfchar", s, re.S):
        for c, t in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
            out[bytes.fromhex(c)] = bytes.fromhex(t).decode("utf-16-be")
    for block in re.findall(r"beginbfrange(.*?)endbfrange", s, re.S):
        for a, b, t in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
            lo, hi, base = int(a, 16), int(b, 16), bytes.fromhex(t).decode("utf-16-be")
            for i in range(hi - lo + 1):
                out[(lo + i).to_bytes(len(a) // 2, "big")] = base[:-1] + chr(ord(base[-1]) + i)
    return out


def codes(s):
    b = bytes(s)
    return [b[i:i + 2] for i in range(0, len(b), 2)]  # krilla writes Identity-H, 2-byte codes


def is_rtl_ligature(text):
    return len(text) > 1 and bool(RTL.search(text))


def op(name, *operands):
    return pikepdf.ContentStreamInstruction(list(operands), pikepdf.Operator(name))


def actual_text(text):
    return op("BDC", pikepdf.Name("/Span"), pikepdf.Dictionary(ActualText=pikepdf.String(text)))


def shown_strings(ins):
    """The byte strings a Tj or TJ draws."""
    items = ins.operands[0] if str(ins.operator) == "TJ" else [ins.operands[0]]
    return [it for it in items if isinstance(it, pikepdf.String)]


def reverse_entries(pdf, page, fonts):
    """rev-entry: write each right-to-left ligature's ToUnicode text backwards."""
    for key, font in page.Resources.Font.items():
        if key not in fonts:
            continue
        cmap = font["/ToUnicode"].read_bytes().decode("latin-1")
        for code, text in fonts[key].items():
            if is_rtl_ligature(text):
                hexcode = code.hex().upper()
                cmap = cmap.replace(f"<{hexcode}> <{text.encode('utf-16-be').hex().upper()}>",
                                    f"<{hexcode}> <{text[::-1].encode('utf-16-be').hex().upper()}>")
        font["/ToUnicode"] = pikepdf.Stream(pdf, cmap.encode("latin-1"))


def wrap_ligatures(ins, font):
    """glyph-at: split one Tj/TJ so each right-to-left ligature is drawn on its own, in /ActualText."""
    out, pending, plain = [], [], b""
    items = list(ins.operands[0]) if str(ins.operator) == "TJ" else [ins.operands[0]]
    for it in items:
        if not isinstance(it, pikepdf.String):
            pending.append(it)  # a kerning number
            continue
        for c in codes(it):
            text = font.get(c, "")
            if not is_rtl_ligature(text):
                plain += c
                continue
            if plain:
                pending.append(pikepdf.String(plain))
                plain = b""
            if pending:
                out.append(op("TJ", pikepdf.Array(pending)))
                pending = []
            out += [actual_text(text), op("TJ", pikepdf.Array([pikepdf.String(c)])), op("EMC")]
        if plain:
            pending.append(pikepdf.String(plain))
            plain = b""
    if pending:
        out.append(op("TJ", pikepdf.Array(pending)))
    return out


def wrap_run(run, font):
    """run-at: one /ActualText with the run's text in reading order, in place of /ReversedChars."""
    drawn = [c for ins in run if str(ins.operator) in ("TJ", "Tj") for s in shown_strings(ins) for c in codes(s)]
    return [actual_text("".join(font.get(c, "") for c in reversed(drawn))), *run, op("EMC")]


def rewrite_content(pdf, page, fonts, variant):
    out, font, stack, run = [], None, [], None
    for ins in pikepdf.parse_content_stream(page):
        name = str(ins.operator)
        if name == "Tf":
            font = fonts.get(str(ins.operands[0]), {})
        inside_reversed = "R" in stack
        if name == "BMC" and str(ins.operands[0]) == "/ReversedChars":
            stack.append("R")
            if variant == "run-at":
                run = []  # collect the run, write it out at its EMC
                continue
        elif name in ("BMC", "BDC"):
            stack.append("other")
        elif name == "EMC" and stack.pop() == "R" and variant == "run-at":
            out += wrap_run(run, font)
            run = None
            continue
        if run is not None:
            run.append(ins)
        elif variant == "glyph-at" and inside_reversed and name in ("TJ", "Tj"):
            out += wrap_ligatures(ins, font)
        else:
            out.append(ins)
    page.Contents = pdf.make_stream(pikepdf.unparse_content_stream(out))


def rewrite(pdf, variant):
    for page in pdf.pages:
        fonts = {k: tounicode(f) for k, f in page.Resources.Font.items() if "/ToUnicode" in f}
        if variant == "rev-entry":
            reverse_entries(pdf, page, fonts)
        else:
            rewrite_content(pdf, page, fonts, variant)


def main():
    run = runinfo.new_run("rtl-actualtext", note=f"rewrites PDFs from typst-4225 run {runinfo.run_id(SRC)}")
    (run / "pdf").mkdir()
    rows = []
    for cid, source, lang, font, std, lines in T.CASES:
        if lang not in RTL_LANGS:
            continue
        want = [T.norm(l) for l in lines]
        for build in ("main", "patch"):
            for variant in VARIANTS:
                dst = run / "pdf" / f"{cid}-{build}-{variant}.pdf"
                with pikepdf.open(SRC / "cases" / f"{cid}-{build}.pdf") as pdf:
                    if variant != "as-is":
                        rewrite(pdf, variant)
                    pdf.save(dst)
                res = {}
                for rd, fn in T.READERS.items():
                    got = [T.norm(l) for l in fn(dst).replace("\x0c", "\n").splitlines() if l.strip()]
                    res[rd] = {"exact": sum(w in got for w in want), "of": len(want), "got": got[: len(want) + 2]}
                rows.append({"case": cid, "font": font, "standard": std, "build": build, "variant": variant,
                             "readers": res})
                print(f"{cid:22} {build:5} {variant:9}", " ".join(f"{k}:{v['exact']}/{v['of']}" for k, v in res.items()),
                      flush=True)
    (run / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    md = [f"# rtl-actualtext results, run {runinfo.run_id(run)}", "",
          f"PDFs from typst-4225 run `{runinfo.run_id(SRC)}`, rewritten. Lines copied exactly.", "",
          "| Case | Typst | Variant | " + " | ".join(T.READERS) + " |", "|---|---|---|" + "---|" * len(T.READERS)]
    for r in rows:
        md.append(f"| {r['case']} ({r['font']}{', ' + r['standard'] if r['standard'] else ''}) | {r['build']} | "
                  f"{r['variant']} | " + " | ".join(f"{v['exact']}/{v['of']}" for v in r["readers"].values()) + " |")
    (run / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
