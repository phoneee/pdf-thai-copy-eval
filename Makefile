# Each study writes its latest run to <study>/results/, tagged by run.json
# (harness commit, reader and tool versions, and the commit of every krilla/Typst build).

PY := .venv/bin/python
export PYTHONPATH := $(CURDIR)/lib

.PHONY: setup test builds producers page thread-411 typst-4225 rtl-actualtext krilla-span typst-thai-fix readers corpus runs

setup:            ## Python and node dependencies, pinned
	uv venv --python 3.14 .venv
	uv pip install --python $(PY) -r requirements.txt
	npm ci

test:             ## self-checks of the scoring and the ToUnicode simulation
	$(PY) lib/test_sim.py
	$(PY) producers/test_norm.py

builds:           ## build every krilla/Typst version in builds.json (cached in $$EVAL_CACHE)
	$(PY) lib/builds.py

producers: test   ## krilla#411: producers x readers, matrix, RESULTS.md, MATRIX.md
	producers/run.sh

page:             ## the illustrated page, from the latest producers and thread-411 runs
	$(PY) producers/page/build_page.py

thread-411:       ## krilla#411: the cases posted in the thread
	$(PY) thread-411/run.py

typst-4225:       ## typst#4225: the reported cases, Typst main vs main + patch
	$(PY) typst-4225/run.py

rtl-actualtext:   ## Arabic ligatures copied reversed: three PDF rewrites of the typst-4225 PDFs
	$(PY) rtl-actualtext/run.py

krilla-span:      ## krilla: keeping /ActualText around per-glyph-mapped clusters
	$(PY) krilla-span/run.py

typst-thai-fix:   ## Thai/Lao with the Typst and krilla fixes; why the rest still fails
	$(PY) typst-thai-fix/run.py

readers:          ## MuPDF's /ActualText bug, without krilla
	$(PY) readers/mupdf_repro.py

corpus:           ## regenerate corpus/cases/*.json and corpus/real_*.txt from their sources
	$(PY) corpus/cases.py

runs:             ## list every run with its harness commit
	@for f in */results/run.json; do \
	  $(PY) -c "import json,sys; r=json.load(open(sys.argv[1])); print(f\"{r['study']:12} {r['id']}  builds: {', '.join(r['builds']) or '-'}\")" $$f; done
