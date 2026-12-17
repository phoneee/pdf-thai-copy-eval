#!/usr/bin/env python3
"""Tag every run with the versions it used.

A study keeps only its latest run, in <study>/results/. Its id is <UTC date-time>-<harness commit>.
new_run() empties that folder and writes run.json there: the harness commit (and whether the tree
had uncommitted changes), the platform, the version of every reader and producer tool, and, for
each krilla/Typst build the run uses, the commit and patch it was built from (lib/builds.py).

  python lib/runinfo.py <study> [build ...]   start a new run and print its folder

Older runs are in git history.
"""
import importlib.metadata as md
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import builds
from paths import ROOT, STUDIES, TOOLS

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
GS = "/opt/homebrew/bin/gs"


def _out(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return (r.stdout or r.stderr).strip().splitlines()[0]
    except (OSError, IndexError, subprocess.TimeoutExpired):
        return None


def harness():
    sha = _out(["git", "-C", str(ROOT), "rev-parse", "--short=9", "HEAD"])
    dirty = bool(subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"],
                                capture_output=True, text=True).stdout.strip())
    return {"commit": sha, "dirty": dirty}


def readers():
    """The version of each text reader, as the extractors in lib/extract.py run it."""
    import pymupdf
    pdfjs = json.loads((ROOT / "node_modules/pdfjs-dist/package.json").read_text())["version"]
    return {
        "PDFKit (Preview)": f"macOS {platform.mac_ver()[0]}",
        "pdf.js (Firefox)": pdfjs,
        "PDFium (Chrome)": f"pypdfium2 {md.version('pypdfium2')}",
        "poppler": _out(["pdftotext", "-v"]),
        "MuPDF": f"{pymupdf.VersionFitz} (PyMuPDF {pymupdf.VersionBind})",
        "Ghostscript": _out([GS, "--version"]),
        "pypdf": md.version("pypdf"),
        "pdfminer.six": md.version("pdfminer.six"),
    }


def tools():
    """Producers that are not built from builds.json: whatever is installed."""
    return {
        "typst (installed)": _out(["typst", "--version"]),
        "LibreOffice": _out([SOFFICE, "--version"]),
        "Chrome": _out([CHROME, "--version"]),
        "XeTeX": _out(["xelatex", "--version"]),
        "LuaHBTeX": _out(["lualatex", "--version"]),
        "veraPDF": _out(["verapdf", "--version"]),
    }


def new_run(study, build_names=(), note=""):
    """Empty <study>/results/ and write run.json there, building what it needs; return the path."""
    h = harness()
    now = datetime.now(timezone.utc)
    run_id = f"{now:%Y%m%d-%H%M}-{h['commit']}" + ("-dirty" if h["dirty"] else "")
    d = STUDIES / study / "results"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    info = {
        "study": study,
        "id": run_id,
        "started": now.isoformat(timespec="seconds"),
        "harness": h,
        "platform": f"macOS {platform.mac_ver()[0]} {platform.machine()}",
        "readers": readers(),
        "tools": tools(),
        "builds": {n: {**builds.record(n), "binary": str(builds.binary(n))} for n in build_names},
        "note": note,
    }
    (d / "run.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return d


def run_id(run_dir):
    """The id recorded in a run's run.json: <UTC date-time>-<harness commit>."""
    return json.loads((run_dir / "run.json").read_text(encoding="utf-8"))["id"]


def describe(run_dir):
    """Markdown lines naming a run and every version in its run.json, for the generated reports."""
    info = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    h = info["harness"]
    lines = [f"Run `{info['id']}` ({info['started']}), harness commit `{h['commit']}`"
             + (" with uncommitted changes" if h["dirty"] else "") + f", {info['platform']}.", ""]
    rows = [("reader", k, v) for k, v in info["readers"].items()]
    rows += [("build", k, f"{v['repo'].split('github.com/')[-1]}@{v['commit'][:9]}"
              + (f" + {v['patch']}" if v.get("patch") else "")
              + (f", krilla@{v['krilla']['commit'][:9]} + {v['krilla']['patch']}" if v.get("krilla") else ""))
             for k, v in info["builds"].items()]
    rows += [("tool", k, v) for k, v in info["tools"].items() if v]
    lines += ["| | name | version |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in rows]
    return "\n".join(lines) + "\n"


def current(study):
    """The run a script should write into or read from: $EVAL_RUN if set, else <study>/results/."""
    if os.environ.get("EVAL_RUN"):
        return Path(os.environ["EVAL_RUN"])
    d = STUDIES / study / "results"
    if not (d / "run.json").exists():
        sys.exit(f"no run for {study}: run `make {study}` first")
    return d


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print(new_run(sys.argv[1], sys.argv[2:]))
