#!/usr/bin/env bash
# Full pipeline. Needs: krilla copy_eval binaries (see README), LibreOffice,
# Chrome, TeX Live, typst, poppler, ghostscript, node, swiftc, uv, veraPDF.
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
$PY test_norm.py
$PY test_sim.py
swiftc -O producers/quartz/quartz_pdf.swift -o producers/quartz/quartz_pdf
swiftc -O extractors/pdfkit_text.swift -o extractors/pdfkit_text
swiftc -O extractors/pdfkit_batch.swift -o extractors/pdfkit_batch
rm -rf out text out_matrix text_matrix
$PY produce.py
$PY sim_perglyph.py --conservative out/krilla-upstream out/krilla-sim
$PY sim_perglyph.py --conservative out/typst-0.15.1 out/typst-sim
$PY extract.py
$PY analyze.py > analysis.txt
$PY score.py
$PY cases.py
$PY matrix.py all
# exit 1 = some file not compliant (a result, reported in MATRIX.md); anything else is an error
verapdf --flavour 2u --format text --recurse out_matrix/krilla-a2u out_matrix/krilla-a2u-sim \
  > out_matrix/verapdf-2u.txt || [ $? -eq 1 ]
{
  sw_vers | paste -sd' ' -
  xelatex --version | head -1
  lualatex --version | head -1
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --version
  /Applications/LibreOffice.app/Contents/MacOS/soffice --version
  typst --version
  pdftotext -v 2>&1 | head -1
  echo "ghostscript $(/opt/homebrew/bin/gs --version)"
  verapdf --version 2>/dev/null | head -1
  node -e "console.log('pdfjs-dist', require('./node_modules/pdfjs-dist/package.json').version)"
  $PY -c "import pymupdf, importlib.metadata as m; print('PyMuPDF', pymupdf.VersionBind, '/ MuPDF', pymupdf.VersionFitz); [print(p, m.version(p)) for p in ('pypdf', 'pdfminer.six', 'pypdfium2')]"
  for b in "${EVAL_SCRATCH:-/tmp}"/krilla-upstream "${EVAL_SCRATCH:-/tmp}"/krilla-0.8.2 "${EVAL_SCRATCH:-/tmp}"/krilla-fork; do echo "$(basename "$b") $(git -C "$b" log -1 --format='%h %s' 2>/dev/null)"; done
} > versions.txt
$PY report.py
$PY mupdf-repro/make.py
$PY report_matrix.py
