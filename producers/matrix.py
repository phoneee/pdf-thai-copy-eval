#!/usr/bin/env python3
"""Systematic layer on top of the hand corpus (lib/produce.py, run by run.sh).

Documents per font (cases from cases.py):
  fresh/<case id>  one case per PDF, so every glyph is at its first use
  mixed-fwd        all cases of the font's sets, one per line, in set order
  mixed-rev        the same lines reversed
  real             Wikipedia lines, corpus/real_<lang>.txt
Producers: BASE, then krilla main / Typst with PDF/A-2u and PDF/UA-1 (MODES), then the
ToUnicode-rewrite simulation (sim_perglyph.py --conservative) applied to SIMS sources.

Usage: matrix.py produce | extract | score | all
Output, in the producers run: out_matrix/<producer>/<font>/<doc>.pdf, text_matrix/<reader>.json,
results_matrix.json
"""
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from rapidfuzz.distance import Levenshtein

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import builds  # noqa: E402
import produce  # noqa: E402
import runinfo  # noqa: E402
from paths import CORPUS, TOOLS  # noqa: E402
from produce import FONTS, run  # noqa: E402
from score import norm  # noqa: E402


def out_dir():
    return runinfo.current("producers") / "out_matrix"


def text_dir():
    return runinfo.current("producers") / "text_matrix"

WORKERS = 8

SETS = {
    "thai": (["NotoSansThai", "THSarabunNew", "Kinnari", "Niramit", "Sarabun"],
             ["thai_matrix", "thai_sara_am"], "real_th.txt"),
    "lao": (["NotoSansLao", "LaoSangamMN"], ["lao_matrix", "lao_sara_am"], "real_lo.txt"),
}
def krilla(build, *extra):
    return lambda f, o: run([str(builds.binary(build)), str(o), f.file, str(f.corpus), *extra])


PRODUCERS = {  # name -> fn(Font, out)
    "krilla-upstream": krilla("krilla-main"),
    "krilla-0.8.2": krilla("krilla-0.8.2"),
    "typst-0.15.1": produce.produce_typst,
    "libreoffice": None,  # batched per font, see produce_libreoffice_jobs
    "xelatex": lambda f, o: produce.produce_tex("xelatex", produce.tex_source(f), o),
    "lualatex-harf": lambda f, o: produce.produce_tex("lualatex", produce.tex_source(f, "HarfBuzz"), o),
    "chrome": produce.produce_chrome,
    "quartz": lambda f, o: run([str(produce.QUARTZ), str(o), f.file, str(f.corpus)]),
    # PDF standards that require a Unicode mapping for every glyph
    "krilla-a2u": krilla("krilla-main", "a2u"),
    "typst-a2u": lambda f, o: produce.produce_typst(f, o, "a-2u"),
    "typst-ua1": lambda f, o: produce.produce_typst(f, o, "ua-1"),
}
SIMS = {"krilla-sim": "krilla-upstream", "typst-sim": "typst-0.15.1", "krilla-a2u-sim": "krilla-a2u"}


def load_cases(names):
    return [c for n in names for c in json.loads((CORPUS / "cases" / f"{n}.json").read_text(encoding="utf-8"))]


def marker(i, script):
    """Three native digits + space in front of each mixed-document line. Scoring finds cases by
    marker, so a reader that joins or splits short lines (PDFium does on Chrome's output) is not
    counted as a mapping failure."""
    zero = 0x0E50 if script == "thai" else 0x0ED0
    return "".join(chr(zero + int(d)) for d in f"{i:03d}") + " "


def documents(font_key):
    """-> {doc name: [lines]} for one font. Mixed documents carry a marker per line."""
    for script, (fonts, sets, real) in SETS.items():
        if font_key in fonts:
            cases = load_cases(sets)
            docs = {f"fresh/{c['id']}": [c["text"]] for c in cases}
            mixed = [marker(i, script) + c["text"] for i, c in enumerate(cases)]
            docs["mixed-fwd"] = mixed
            docs["mixed-rev"] = mixed[::-1]
            docs["real"] = [l for l in (CORPUS / real).read_text(encoding="utf-8").splitlines() if l]
            return docs
    raise KeyError(font_key)


def split_markers(text, lines):
    """-> {marker: extracted text up to the next marker found}, searching markers in document order."""
    flat = re.sub(r"\s+", " ", text)
    found, pos = [], 0
    for line in lines:
        m = line[:4]
        i = flat.find(m.strip(), pos)
        if i >= 0:
            found.append((m, i))
            pos = i + 3
    out = {}
    for k, (m, i) in enumerate(found):
        end = found[k + 1][1] if k + 1 < len(found) else len(flat)
        out[m] = flat[i + 3:end]
    return out


def all_fonts():
    return [f for fonts, _, _ in SETS.values() for f in fonts]


def jobs_for(producer, tmp):
    """-> [(Font with its corpus pointing at a temp file, out path)] still to produce."""
    jobs = []
    for key in all_fonts():
        for doc, lines in documents(key).items():
            out = out_dir() / producer / key / f"{doc}.pdf"
            if out.exists() and out.stat().st_size:
                continue
            corpus = tmp / producer / key / f"{doc}.txt"
            corpus.parent.mkdir(parents=True, exist_ok=True)
            corpus.write_text("\n".join(lines) + "\n", encoding="utf-8")
            out.parent.mkdir(parents=True, exist_ok=True)
            jobs.append((FONTS[key]._replace(corpus=corpus), out))
    return jobs


def produce_libreoffice_jobs(jobs):
    by_family = {}
    for font, out in jobs:
        by_family.setdefault(font.file, []).append((font, out))
    failures = []
    for group in by_family.values():
        try:
            produce.produce_libreoffice_batch(group[0][0], [(produce.libreoffice_fodt(f), o) for f, o in group])
        except Exception as e:  # keep going; failures are reported and counted
            failures += [(str(o), str(e)[:300]) for _, o in group]
    return failures


def produce_all():
    failures = {}
    with tempfile.TemporaryDirectory() as d:
        for name, fn in PRODUCERS.items():
            jobs = jobs_for(name, Path(d))
            print(f"{name}: {len(jobs)} PDFs to make", flush=True)
            if not jobs:
                continue
            if fn is None:
                failures[name] = produce_libreoffice_jobs(jobs)
                continue

            def one(job, fn=fn):
                try:
                    fn(*job)
                    return None
                except Exception as e:
                    return (str(job[1]), str(e)[:300])
            first = one(jobs[0])  # serial first run warms font caches (luaotfload, fontconfig)
            with ThreadPoolExecutor(WORKERS) as pool:
                rest = list(pool.map(one, jobs[1:]))
            failures[name] = [f for f in [first, *rest] if f]
    for dst, src in SIMS.items():
        failures[dst] = simulate_dir(src, dst)
    (out_dir() / "failures.json").write_text(json.dumps(failures, indent=1, ensure_ascii=False), encoding="utf-8")
    for name, fs in failures.items():
        if fs:
            print(f"FAIL {name}: {len(fs)} (first: {fs[0]})", file=sys.stderr)


def _simulate_font(args):
    from sim_perglyph import simulate
    src_dir, dst_dir, key = args
    failures = []
    for src in sorted((src_dir / key).rglob("*.pdf")):
        dst = dst_dir / key / src.relative_to(src_dir / key)
        if dst.exists() and dst.stat().st_size:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            simulate(src, dst, conservative=True, font_key=key)
        except Exception as e:
            failures.append((str(dst), str(e)[:300]))
    return failures


def simulate_dir(src, dst):
    with ProcessPoolExecutor(WORKERS) as pool:
        parts = pool.map(_simulate_font, [(out_dir() / src, out_dir() / dst, k) for k in all_fonts()])
    return [f for p in parts for f in p]


# --- extraction ------------------------------------------------------------------------------
def _batch_tool(cmd, paths, chunk):
    """Run a batch extractor ({path: text} JSON on stdout) over chunks; isolate failures per file."""
    def run_chunk(part):
        r = subprocess.run(cmd, input="\n".join(map(str, part)), capture_output=True, text=True)
        if r.returncode == 0:
            return json.loads(r.stdout)
        if len(part) == 1:
            return {str(part[0]): None}
        return {**run_chunk(part[: len(part) // 2]), **run_chunk(part[len(part) // 2:])}
    chunks = [paths[i:i + chunk] for i in range(0, len(paths), chunk)]
    out = {}
    with ThreadPoolExecutor(WORKERS) as pool:
        for part in pool.map(run_chunk, chunks):
            out.update(part)
    if paths and all(v is None for v in out.values()):  # the tool itself is broken, not one PDF
        raise SystemExit(f"{cmd[-1]} failed on every PDF")
    return out


def _per_file(fn, paths):
    def safe(p):
        try:
            return str(p), fn(p)
        except Exception:
            return str(p), None
    with ThreadPoolExecutor(WORKERS) as pool:
        return dict(pool.map(safe, paths))


def _python_readers(paths):
    import extract
    out = {name: {} for name in ("MuPDF", "PDFium", "pdfminer", "pypdf")}
    for p in paths:
        for name in out:
            try:
                out[name][str(p)] = extract.EXTRACTORS[name][0](p)
            except Exception:
                out[name][str(p)] = None
    return out


def extract_all():
    import extract
    text_dir().mkdir(exist_ok=True)
    paths = sorted(out_dir().rglob("*.pdf"))
    print(f"extracting {len(paths)} PDFs", flush=True)
    texts = {
        "PDFKit": _batch_tool([str(TOOLS / "extractors/pdfkit_batch")], paths, 300),
        "pdf.js": _batch_tool(["node", str(TOOLS / "extractors/pdfjs_batch.mjs")], paths, 150),
        "poppler": _per_file(extract.poppler, paths),
        "Ghostscript": _per_file(extract.ghostscript, paths),
    }
    chunks = [paths[i::WORKERS] for i in range(WORKERS)]
    with ProcessPoolExecutor(WORKERS) as pool:
        for part in pool.map(_python_readers, chunks):
            for name, d in part.items():
                texts.setdefault(name, {}).update(d)
    for name, d in texts.items():
        rel = {str(Path(p).relative_to(out_dir())): t for p, t in d.items()}
        (text_dir() / f"{name}.json").write_text(json.dumps(rel, ensure_ascii=False), encoding="utf-8")
        print(f"{name}: {sum(t is None for t in rel.values())} failures", flush=True)


# --- scoring ---------------------------------------------------------------------------------
TIERS = ("strict", "am", "chars")
# HarfBuzz decomposes SARA AM into NIKHAHIT + SARA AA and moves NIKHAHIT back over the above-base
# marks before it (IS_ABOVE_BASE_MARK in hb-ot-shaper-thai.cc: U+0E31, 0E34-0E37, 0E3B, 0E47-0E4E,
# Lao + 0x80). Per-glyph text therefore reads U+0E4D U+0E48 U+0E32 where NFKC of the source gives
# U+0E48 U+0E4D U+0E32. Moving NIKHAHIT forward over that run again makes the two comparable.
_ABOVE = "\u0E31\u0E34-\u0E37\u0E3B\u0E47-\u0E4C\u0E4E\u0EB1\u0EB4-\u0EB7\u0EBB\u0EC7-\u0ECC\u0ECE"
AM_ORDER = re.compile(f"([\u0E4D\u0ECD])([{_ABOVE}]+)([\u0E32\u0EB2])")


def norm_t(s, tier):
    """strict: whitespace runs collapsed. am: also NFKC (and Cf removed) with SARA AM mark order
    unified, i.e. SARA AM counts as equal to its per-glyph form. chars: am without any whitespace."""
    if tier == "strict":
        return norm(s, "strict")
    s = norm(s, "nfkc")
    if tier == "chars":
        s = re.sub(r"\s", "", s)
    return AM_ORDER.sub(r"\2\1\3", s)


def score_lines(expected, text):
    """[[strict ok, chars ok] per expected line]: some extracted line equals it."""
    pools = {t: {norm_t(l, t) for l in text.splitlines()} for t in TIERS}
    return [[norm_t(e, t) in pools[t] for t in TIERS] for e in expected]


def cer(expected, text):
    out = []
    for t in TIERS:
        e, g = norm_t(" ".join(expected), t), norm_t(text, t)
        out.append(round(Levenshtein.distance(e, g) / max(1, len(e)), 4))
    return out


def score_all():
    readers = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in text_dir().glob("*.json")}
    producers = [*PRODUCERS, *SIMS]
    res = {}
    for prod in producers:
        for key in all_fonts():
            docs = documents(key)
            cases = {c["text"]: c["id"] for c in load_cases(next(s for f, s, _ in SETS.values() if key in f))}
            for reader, texts in readers.items():
                cell = res.setdefault(prod, {}).setdefault(key, {}).setdefault(reader, {})
                for doc, lines in docs.items():
                    t = texts.get(f"{prod}/{key}/{doc}.pdf")
                    if t is None:  # missing PDF or extractor failure: counted as fail, flagged
                        cell.setdefault("missing", []).append(doc)
                        t = ""
                    if doc.startswith("fresh/"):
                        cell.setdefault("fresh", {})[doc[6:]] = [norm_t(t, x) == norm_t(lines[0], x) for x in TIERS]
                    elif doc.startswith("mixed"):
                        got = split_markers(t, lines)
                        cell[doc] = {cases[l[4:]]: [m in got and norm_t(got[m], x) == norm_t(l[4:], x) for x in TIERS]
                                     for l in lines for m in [l[:4]]}
                    else:
                        cell[doc] = {"ok": score_lines(lines, t), "cer": cer(lines, t)}
    (runinfo.current("producers") / "results_matrix.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    summary(res)


def summary(res):
    th = SETS["thai"][0]
    print(f"{'Thai, exact %':26}" + "".join(f"{r:>12}" for r in ("PDFKit", "pdf.js", "PDFium", "MuPDF")))
    for prod in res:
        cells = []
        for r in ("PDFKit", "pdf.js", "PDFium", "MuPDF"):
            fr = [v[0] for k in th for v in res[prod][k][r].get("fresh", {}).values()]
            mx = [v[0] for k in th for v in res[prod][k][r].get("mixed-fwd", {}).values()]
            rl = [v[0] for k in th for v in res[prod][k][r].get("real", {}).get("ok", [])]
            pct = lambda xs: f"{100 * sum(xs) / max(1, len(xs)):.0f}"
            cells.append(f"{pct(fr)}/{pct(mx)}/{pct(rl)}")
        print(f"{prod:26}" + "".join(f"{c:>12}" for c in cells))
    print("(fresh / mixed-fwd / real)")


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("produce", "all"):
        produce_all()
    if step in ("extract", "all"):
        extract_all()
    if step in ("score", "all"):
        score_all()
