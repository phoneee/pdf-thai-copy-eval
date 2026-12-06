#!/usr/bin/env bash
# The producers study (krilla#411): every producer x every reader on the hand corpus, then the
# systematic matrix, then the reports. Needs LibreOffice, Chrome, TeX Live, typst, poppler,
# Ghostscript, node, swiftc and veraPDF installed; krilla is built from builds.json.
#
#   make producers     (or: studies/producers/run.sh)
#
# Everything is written into a new run folder, runs/<id>/, tagged by run.json.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
HERE=$ROOT/studies/producers
PY=$ROOT/.venv/bin/python
export PYTHONPATH=$ROOT/lib

swiftc -O "$ROOT/tools/quartz/quartz_pdf.swift" -o "$ROOT/tools/quartz/quartz_pdf"
swiftc -O "$ROOT/tools/extractors/pdfkit_text.swift" -o "$ROOT/tools/extractors/pdfkit_text"
swiftc -O "$ROOT/tools/extractors/pdfkit_batch.swift" -o "$ROOT/tools/extractors/pdfkit_batch"

EVAL_RUN=$($PY "$ROOT/lib/runinfo.py" producers krilla-main krilla-0.8.2 krilla-branch)
export EVAL_RUN
echo "run: $EVAL_RUN"

$PY "$ROOT/lib/produce.py"
$PY "$ROOT/lib/sim_perglyph.py" --conservative "$EVAL_RUN/out/krilla-upstream" "$EVAL_RUN/out/krilla-sim"
$PY "$ROOT/lib/sim_perglyph.py" --conservative "$EVAL_RUN/out/typst-0.15.1" "$EVAL_RUN/out/typst-sim"
$PY "$ROOT/lib/extract.py" || true  # a reader crash is recorded as empty text, and is a result
$PY "$ROOT/lib/analyze.py" > "$EVAL_RUN/analysis.txt"
$PY "$ROOT/lib/score.py"
$PY "$HERE/matrix.py" all
# exit 1 = some file not compliant (a result, reported in MATRIX.md); anything else is an error
verapdf --flavour 2u --format text --recurse "$EVAL_RUN/out_matrix/krilla-a2u" "$EVAL_RUN/out_matrix/krilla-a2u-sim" \
  > "$EVAL_RUN/out_matrix/verapdf-2u.txt" || [ $? -eq 1 ]
$PY "$HERE/report.py"
$PY "$HERE/report_matrix.py"
