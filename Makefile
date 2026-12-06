# Each study writes a new run folder, studies/<study>/runs/<id>/, tagged by run.json
# (harness commit, reader and tool versions, and the commit of every krilla/Typst build).

PY := .venv/bin/python
export PYTHONPATH := $(CURDIR)/lib

.PHONY: setup test builds producers page thread-411 typst-4225 krilla-span readers corpus runs

setup:            ## Python and node dependencies, pinned
	uv venv --python 3.14 .venv
	uv pip install --python $(PY) -r requirements.txt
	npm ci

test:             ## self-checks of the scoring and the ToUnicode simulation
	$(PY) lib/test_sim.py
	$(PY) studies/producers/test_norm.py

builds:           ## build every krilla/Typst version in builds.json (cached in $$EVAL_CACHE)
	$(PY) lib/builds.py

producers: test   ## krilla#411: producers x readers, matrix, RESULTS.md, MATRIX.md
	studies/producers/run.sh

page:             ## the illustrated page, from the latest producers and thread-411 runs
	$(PY) studies/producers/page/build_page.py

thread-411:       ## krilla#411: the cases posted in the thread
	$(PY) studies/thread-411/run.py

typst-4225:       ## typst#4225: the reported cases, Typst main vs main + patch
	$(PY) studies/typst-4225/run.py

krilla-span:      ## krilla: keeping /ActualText around per-glyph-mapped clusters
	$(PY) studies/krilla-span/run.py

readers:          ## MuPDF's /ActualText bug, without krilla
	$(PY) studies/readers/mupdf_repro.py

corpus:           ## regenerate corpus/cases/*.json and corpus/real_*.txt from their sources
	$(PY) corpus/cases.py

runs:             ## list every run with its harness commit
	@for f in studies/*/runs/*/run.json; do \
	  $(PY) -c "import json,sys; r=json.load(open(sys.argv[1])); print(f\"{r['study']:12} {r['id']}  builds: {', '.join(r['builds']) or '-'}\")" $$f; done
