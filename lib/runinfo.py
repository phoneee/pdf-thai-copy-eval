#!/usr/bin/env python3
"""Tag every run with the versions it used.

A run lives in studies/<study>/runs/<id>/, where <id> is <UTC date-time>-<harness commit>.
new_run() creates the folder and writes run.json there: the harness commit (and whether the tree
had uncommitted changes), the platform, the version of every reader and producer tool, and, for
each krilla/Typst build the run uses, the commit and patch it was built from (lib/builds.py).

  python lib/runinfo.py <study> [build ...]   create a run folder and print its path
"""
import importlib.metadata as md
import json
import os
import platform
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
    """Create studies/<study>/runs/<id>/ with run.json, building what it needs; return the path."""
    h = harness()
    now = datetime.now(timezone.utc)
    run_id = f"{now:%Y%m%d-%H%M}-{h['commit']}" + ("-dirty" if h["dirty"] else "")
    d = STUDIES / study / "runs" / run_id
    d.mkdir(parents=True, exist_ok=True)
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


def describe(run_dir):
    """Markdown lines naming a run and every version in its run.json, for the generated reports."""
    info = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    h = info["harness"]
    lines = [f"Run `{info['id']}` ({info['started']}), harness commit `{h['commit']}`"
             + (" with uncommitted changes" if h["dirty"] else "") + f", {info['platform']}.", ""]
    rows = [("reader", k, v) for k, v in info["readers"].items()]
    rows += [("build", k, f"{v['repo'].split('github.com/')[-1]}@{v['commit'][:9]}"
              + (f" + {v['patch']}" if v.get("patch") else "")) for k, v in info["builds"].items()]
    rows += [("tool", k, v) for k, v in info["tools"].items() if v]
    lines += ["| | name | version |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in rows]
    return "\n".join(lines) + "\n"


def current(study):
    """The run a script should write into or read from: $EVAL_RUN if set, else the newest run."""
    if os.environ.get("EVAL_RUN"):
        return Path(os.environ["EVAL_RUN"])
    runs = sorted(p for p in (STUDIES / study / "runs").glob("2*") if (p / "run.json").exists())
    if not runs:
        sys.exit(f"no run for {study}: run `make {study}` first")
    return runs[-1]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print(new_run(sys.argv[1], sys.argv[2:]))
