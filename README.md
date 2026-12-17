# pdf-thai-copy-eval

I write Thai documents with Typst. When I copy text out of the PDF, some words come out wrong:
`ซึ่ง` becomes `ซึ่ซึ่ง`. This repo is how I tested where that comes from.

## What I found

- The problem is shared between Typst and krilla, the library Typst uses to write the PDF.
- **Typst:** when a mark sits on top of another mark (like ่ on top of ึ), the font moves it up.
  Typst then starts a new text item for that mark. krilla gets the mark on its own, outside its
  word, and writes the text of the whole cluster again for it. So the text is doubled.
- **krilla:** it gives the text of a whole cluster once (`/ActualText`), but the single glyphs
  inside do not get their own correct text (ToUnicode). Apps that only look at ToUnicode copy
  wrong characters.
- **PDF apps read text in different ways.** Chrome uses `/ActualText`. Preview and Firefox use
  only ToUnicode. So the same PDF copies differently in each app.
- **ำ (SARA AM):** with one character per glyph, ำ copies as ◌ํ + า. Unicode defines that as its
  compatibility decomposition, so search that normalizes with NFKC treats both the same. Hiding
  ◌ํ behind an invisible U+2060 (what my fork tried) is worse: apps copy the U+2060 too.

## How I tested

- Make a PDF with Typst (and with other tools for comparison), then copy the text back out:
  with poppler (`pdftotext`), and by hand in Preview, Acrobat, Chrome and Firefox.
- Compare the copied text with the text I typed, line by line.
- My main test word is `กซึ่งก`. `ซึ่ง` ("which") is a very common Thai word. I put `ก` on both
  sides because `ก` has no marks. If only `ซึ่` is doubled and the `ก`s are fine, the problem is
  in the stacked cluster, not in the whole line.

## What I checked myself, and what I didn't

- I used Claude Opus 5.5 to investigate and to write the scripts.
- I checked the Thai results myself. Thai is my language. I also checked the Latin ones
  (DIN 91379, Monégasque).
- The other scripts (Lao, Khmer, Devanagari, Bengali, Arabic, Persian, Urdu) are checked only by
  script, against their source text. I can't read them. If you can, please open an issue.
- Which app reads which part of the PDF was found by testing each app with the scripts. I did
  not read the apps' source code myself.

## Where to look

| Question | Folder |
|---|---|
| Why is Typst text doubled? ([typst#4225](https://github.com/typst/typst/issues/4225)) | [`typst-4225`](typst-4225/) |
| How do krilla, LibreOffice, LaTeX, Chrome and Quartz compare? ([krilla#411](https://github.com/LaurenzV/krilla/issues/411)) | [`producers`](producers/), and the [page with pictures](https://phoneee.github.io/pdf-thai-copy-eval/report/) |
| Why do Arabic ligatures copy reversed (`في` → `يف`)? Can the PDF fix it? | [`rtl-actualtext`](rtl-actualtext/) |
| Do the examples posted in krilla#411 still fail? | [`thread-411`](thread-411/) |
| Should krilla keep `/ActualText` on clusters it maps glyph by glyph? | [`krilla-span`](krilla-span/) |
| With the Typst and krilla fixes together, how much Thai and Lao copies right, and why does the rest fail? | [`typst-thai-fix`](typst-thai-fix/) |
| Bugs in the readers themselves (MuPDF) | [`readers`](readers/) |
| Everything I checked before posting upstream | [VERIFICATION.md](VERIFICATION.md) |

## Run it yourself (macOS)

You need uv, node, Rust and Xcode command line tools. The producers study also needs
LibreOffice, Chrome, TeX Live, typst and veraPDF.

```sh
make setup        # Python and node packages, pinned versions
make test         # small self-checks
make builds       # build the krilla and Typst versions listed in builds.json
make typst-4225   # or: producers, page, thread-411, krilla-span, typst-thai-fix, readers
```

Each folder keeps its latest run in `results/`. The `run.json` there says which version of
everything was used: this repo's commit, each reader, and the exact krilla and Typst commits.
A new run replaces `results/`; older runs are in git history. `make runs` lists the current ones.

Some fonts can't be shared, so they are read from `~/Library/Fonts` (set `USER_FONTS` to change
it). The fonts in `fonts/` are all open licensed.
