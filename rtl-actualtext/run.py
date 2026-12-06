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


def op(name, *operands):
    return pikepdf.ContentStreamInstruction(list(operands), pikepdf.Operator(name))


def actual_text(text):
    return op("BDC", pikepdf.Name("/Span"), pikepdf.Dictionary(ActualText=pikepdf.String(text)))


def rewrite(pdf, variant):
    for page in pdf.pages:
        fonts = {k: tounicode(f) for k, f in page.Resources.Font.items() if "/ToUnicode" in f}
        if variant == "rev-entry":
            for k, f in page.Resources.Font.items():
                tu = fonts.get(k)
                if not tu:
                    continue
                s = f["/ToUnicode"].read_bytes().decode("latin-1")
                for c, t in tu.items():
                    if len(t) > 1 and RTL.search(t):
                        old = f"<{c.hex().upper()}> <{t.encode('utf-16-be').hex().upper()}>"
                        new = f"<{c.hex().upper()}> <{t[::-1].encode('utf-16-be').hex().upper()}>"
                        s = s.replace(old, new)
                f["/ToUnicode"] = pikepdf.Stream(pdf, s.encode("latin-1"))
            continue
        out, font, stack, run = [], None, [], None
        for ins in pikepdf.parse_content_stream(page):
            name = str(ins.operator)
            if name == "Tf":
                font = fonts.get(str(ins.operands[0]), {})
            in_rev = "R" in stack
            if name == "BMC" and str(ins.operands[0]) == "/ReversedChars":
                stack.append("R")
                if variant == "run-at":
                    run = []  # collect the run, emit it at EMC
                    continue
            elif name in ("BMC", "BDC"):
                stack.append("o")
            elif name == "EMC":
                top = stack.pop()
                if top == "R" and variant == "run-at":
                    shown = [c for i in run if str(i.operator) in ("TJ", "Tj")
                             for s in (i.operands[0] if str(i.operator) == "TJ" else [i.operands[0]])
                             if isinstance(s, pikepdf.String) for c in codes(s)]
                    logical = "".join(font.get(c, "") for c in reversed(shown))
                    out += [actual_text(logical), *run, op("EMC")]
                    run = None
                    continue
            if run is not None:
                run.append(ins)
                continue
            if variant == "glyph-at" and in_rev and name in ("TJ", "Tj"):
                items = list(ins.operands[0]) if name == "TJ" else [ins.operands[0]]
                pending = []
                for it in items:
                    if not isinstance(it, pikepdf.String):
                        pending.append(it)
                        continue
                    plain = b""
                    for c in codes(it):
                        t = font.get(c, "")
                        if len(t) > 1 and RTL.search(t):
                            if plain:
                                pending.append(pikepdf.String(plain))
                                plain = b""
                            if pending:
                                out.append(op("TJ", pikepdf.Array(pending)))
                                pending = []
                            out += [actual_text(t), op("TJ", pikepdf.Array([pikepdf.String(c)])), op("EMC")]
                        else:
                            plain += c
                    if plain:
                        pending.append(pikepdf.String(plain))
                if pending:
                    out.append(op("TJ", pikepdf.Array(pending)))
                continue
            out.append(ins)
        page.Contents = pdf.make_stream(pikepdf.unparse_content_stream(out))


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
