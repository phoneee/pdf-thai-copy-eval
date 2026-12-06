// Batch pdf.js text extraction, same text assembly as pdfjs_text.mjs.
//   node pdfjs_batch.mjs < paths.txt  ->  {path: text} JSON on stdout
import { readFileSync } from "node:fs";
import { getDocument } from "pdfjs-dist/legacy/build/pdf.mjs";

const paths = readFileSync(0, "utf8").split("\n").filter(Boolean);
const out = {};
for (const path of paths) {
  const task = getDocument({ data: new Uint8Array(readFileSync(path)), useSystemFonts: false, verbosity: 0 });
  const doc = await task.promise;
  let text = "";
  for (let p = 1; p <= doc.numPages; p++) {
    const tc = await (await doc.getPage(p)).getTextContent();
    for (const it of tc.items) text += it.str + (it.hasEOL ? "\n" : "");
    text += "\n";
  }
  await task.destroy();  // pdf.js 6 removed PDFDocumentProxy.destroy()
  out[path] = text;
}
process.stdout.write(JSON.stringify(out));
