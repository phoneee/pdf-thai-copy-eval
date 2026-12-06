"""Every path the harness uses, in one place."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "lib"
TOOLS = ROOT / "tools"
CORPUS = ROOT / "corpus"
FONT_DIR = ROOT / "fonts"  # redistributable (OFL) fonts, committed
STUDIES = ROOT  # each study is a top-level folder

# Fonts that may not be redistributed are read from where they are installed.
USER_FONTS = Path(os.environ.get("USER_FONTS", Path.home() / "Library/Fonts"))
SYSTEM_FONTS = Path("/System/Library/Fonts/Supplemental")

# Source checkouts and binaries built from builds.json (lib/builds.py).
CACHE = Path(os.environ.get("EVAL_CACHE", Path.home() / ".cache/pdf-thai-copy-eval"))
