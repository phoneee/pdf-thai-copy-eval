# pdf-thai-copy-eval

Measures whether the text you copy out of a PDF matches the text that was typeset, for Thai and
other complex scripts, across PDF producers (krilla, Typst, LibreOffice, LaTeX, Chrome, Quartz)
and PDF readers (Preview, Firefox, Chrome, poppler, MuPDF, pypdf, pdfminer, Ghostscript).

## Start here

| Question | Study | Read |
|---|---|---|
| Why does copied Thai text come out doubled in PDFs made with Typst? ([typst#4225](https://github.com/typst/typst/issues/4225)) | [`studies/typst-4225`](studies/typst-4225/) | its README, then section A of [VERIFICATION.md](VERIFICATION.md) |
| How do krilla, LibreOffice, LaTeX, Chrome and Quartz compare? ([krilla#411](https://github.com/LaurenzV/krilla/issues/411)) | [`studies/producers`](studies/producers/) | the [illustrated page](https://phoneee.github.io/pdf-thai-copy-eval/studies/producers/page/), RESULTS.md, MATRIX.md |
| Do the cases posted in krilla#411 reproduce? | [`studies/thread-411`](studies/thread-411/) | `runs/<latest>/results.json` |
| Should krilla keep `/ActualText` around clusters it maps glyph by glyph? | [`studies/krilla-span`](studies/krilla-span/) | `runs/<latest>/results.json` |
| Reader bugs (MuPDF, pdf.js) | [`studies/readers`](studies/readers/) | RESULTS.md |
| What was checked before anything was posted upstream? | | [VERIFICATION.md](VERIFICATION.md) |

## How this was tested, and its scope

- The analysis, scripts and runs were done with the help of Claude Opus 5.5. Every number in this
  repository comes from a run of the scripts here; each run is committed with its `run.json`.
- The scope follows the problems I suspected. I checked the Thai results myself as a native reader.
- Cases in other scripts (Lao, Devanagari, Bengali, Khmer, Myanmar, Arabic, Persian, Urdu, Latin
  with combining marks) are compared by script against their source text. I cannot judge them as
  a reader; review from people who read those scripts is welcome (open an issue).

## Layout

```
lib/        readers (extract.py), producers (produce.py), scoring, ToUnicode simulation,
            paths.py, builds.py (pinned krilla/Typst builds), runinfo.py (run tagging)
tools/      pdf.js and PDFKit extractors, the Quartz producer, krilla's copy_eval example,
            the Typst patch
corpus/     input text: Thai, Lao, Latin (DIN 91379), Devanagari, Khmer, Bengali, Myanmar,
            Wikipedia lines, generated case sets
fonts/      OFL fonts used by the studies (others are read from where they are installed)
studies/    one folder per question, each with run.py (or run.sh) and runs/
builds.json the krilla and Typst commits (and patch) the studies build and use
```

## Runs and versions

Every study run writes a new folder `studies/<study>/runs/<id>/`, where `<id>` is the UTC
date-time plus the harness commit (`-dirty` if the tree had uncommitted changes). Its `run.json`
records:

- the harness commit;
- the version of every reader (pdf.js, PDFium, poppler, MuPDF, pypdf, pdfminer, Ghostscript, and
  the macOS version for PDFKit);
- the installed producer tools (typst, LibreOffice, Chrome, TeX, veraPDF);
- for each krilla/Typst build: repository, commit, patch and their hashes (from `builds.json`).

Generated reports (RESULTS.md, MATRIX.md, the page) name the run they come from. `make runs`
lists all runs.

## Reproduce (macOS)

Requirements: uv, node, Rust, Xcode command line tools (swiftc), poppler, Ghostscript, and for the
producers study also LibreOffice, Google Chrome, TeX Live (xelatex, lualatex), typst and veraPDF.

```sh
make setup        # .venv from requirements.txt, node_modules from package-lock.json
make test         # self-checks
make builds       # krilla and Typst from builds.json, into ~/.cache/pdf-thai-copy-eval
make typst-4225   # or: producers, page, thread-411, krilla-span, readers
```

Fonts that may not be redistributed (TH Sarabun New, Kinnari, the installed Noto Sans/Serif Thai,
Libertinus Serif, Noto Serif Devanagari, Apple system fonts) are read from `$USER_FONTS` (default
`~/Library/Fonts`) and `/System/Library/Fonts`. App screenshots for the page:
`studies/producers/screenshots/capture.sh` (needs Accessibility and Screen Recording permission).

`drafts/` holds the issue comments and notes this work fed into.
