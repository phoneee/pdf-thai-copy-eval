#!/bin/zsh
# Screenshots from real apps, for the page. One short Thai text in Sarabun: krilla main's PDF, and
# the same PDF with the ToUnicode rewrite (sim_perglyph.py). Each is opened in Preview (PDFKit),
# Chrome (PDFium) and the pdf.js viewer; inside each app: select all, copy, screenshot. The copied
# text is saved next to each screenshot. These are illustrations: the scores come from `make producers`.
#
# macOS only. Needs the krilla-main build (lib/builds.py), node with puppeteer and the
# Chrome for Testing it downloads, gh (to fetch the pdf.js release), and Accessibility + Screen
# Recording permission for the terminal (Preview is driven through its menus, not keystrokes).
set -euo pipefail
HERE=${0:a:h}; ROOT=${HERE:h:h:h}; OUT=$HERE/out
SCRATCH=${TMPDIR:-/tmp}/pdf-thai-copy-eval; WWW=$SCRATCH/shots-www; PORT=${SHOTS_PORT:-8791}
PDFJS=$(node -p "require('$ROOT/node_modules/pdfjs-dist/package.json').version")
mkdir -p $OUT $WWW $SCRATCH/shots-pdf/main

N=$(grep -c . $ROOT/corpus/demo.txt)  # lines: sizes the Preview window and the browser viewport

# 1. the two PDFs (sim_perglyph.py finds the font by file name, so build as Sarabun.pdf, then rename)
KRILLA=$($ROOT/.venv/bin/python -c "import sys; sys.path.insert(0, '$ROOT/lib'); import builds; print(builds.binary('krilla-main'))")
$KRILLA $SCRATCH/shots-pdf/main/Sarabun.pdf \
  $ROOT/fonts/Sarabun-Regular.ttf $ROOT/corpus/demo.txt
$ROOT/.venv/bin/python $ROOT/lib/sim_perglyph.py $SCRATCH/shots-pdf/main $SCRATCH/shots-pdf/rewrite
cp $SCRATCH/shots-pdf/main/Sarabun.pdf $WWW/krilla-main.pdf
cp $SCRATCH/shots-pdf/rewrite/Sarabun.pdf $WWW/krilla-rewrite.pdf
cp $WWW/krilla-main.pdf $WWW/krilla-rewrite.pdf $OUT/  # page/glyphs.py reads them

# 2. Preview: menu clicks only, so nothing is typed into whatever app is in front
preview() {  # $1 pdf, $2 out prefix
  local name=${1:t}
  printf '' | pbcopy
  open -a Preview $1
  for try in 1 2 3; do  # Preview can still be busy right after opening
    osascript - $name $((100 + 36 * N)) <<'OSA'
on run argv
  set docName to item 1 of argv
  set winH to (item 2 of argv) as integer
  tell application "Preview" to activate
  tell application "System Events" to tell process "Preview"
    repeat 50 times  -- the window title here is "<file> – 1 page"
      if exists (first window whose name starts with docName) then exit repeat
      delay 0.2
    end repeat
    set w to first window whose name starts with docName
    set position of w to {40, 60}
    set size of w to {900, winH}
    click menu item "Zoom to Fit" of menu "View" of menu bar 1
    delay 0.5
    click menu item "Select All" of menu "Edit" of menu bar 1
    delay 0.3
    click menu item "Copy" of menu "Edit" of menu bar 1
  end tell
  delay 0.5
end run
OSA
    [ -n "$(pbpaste)" ] && break
  done
  [ -n "$(pbpaste)" ] || { echo "Preview: nothing copied from $name" >&2; exit 1; }
  screencapture -o -x -l$(osascript -e "tell application \"Preview\" to get id of window \"$name\"") $2.png
  $ROOT/.venv/bin/python -c "import pymupdf, sys  # the text sits in the left part of the page: keep 400 pt of width
p = pymupdf.Pixmap(sys.argv[1]); o = pymupdf.Pixmap(p.colorspace, pymupdf.IRect(0, 0, 800, p.height), p.alpha)
o.copy(p, o.irect); o.save(sys.argv[1])" $2.png
  pbpaste > $2.txt
  osascript -e "tell application \"Preview\" to close window \"$name\""
  echo "$2: $(wc -c < $2.txt | tr -d ' ') bytes copied"
}
for v in main rewrite; do preview $WWW/krilla-$v.pdf $OUT/preview-$v; done

# 3. Chrome (PDFium) and the pdf.js viewer, headless, with their own profile
[ -f $WWW/pdfjs/web/viewer.html ] || {
  gh release download v$PDFJS -R mozilla/pdf.js -p "pdfjs-$PDFJS-dist.zip" -O $SCRATCH/pdfjs.zip --clobber
  unzip -q -o $SCRATCH/pdfjs.zip -d $WWW/pdfjs
}
python3 -m http.server $PORT --bind 127.0.0.1 -d $WWW >/dev/null 2>&1 &
SERVER=$!; trap 'kill $SERVER' EXIT
until curl -sf -o /dev/null http://127.0.0.1:$PORT/; do sleep 0.2; done
for v in main rewrite; do
  node $HERE/browser.mjs "http://127.0.0.1:$PORT/krilla-$v.pdf#zoom=130&navpanes=0" $OUT/chrome-$v $((150 + 63 * N))
  node $HERE/browser.mjs "http://127.0.0.1:$PORT/pdfjs/web/viewer.html?file=/krilla-$v.pdf#zoom=130" $OUT/pdfjs-$v $((150 + 63 * N))
done

{ sw_vers -productVersion | sed 's/^/macOS /'
  defaults read /System/Applications/Preview.app/Contents/Info CFBundleShortVersionString | sed 's/^/Preview /'
  node -e "import(process.env.PUPPETEER ?? 'puppeteer').then(async m => { const b = await m.default.launch(); console.log('Chrome for Testing ' + (await b.version()).split('/')[1]); await b.close() })"
  echo "pdf.js viewer $PDFJS"; } > $OUT/versions.txt
cat $OUT/versions.txt
