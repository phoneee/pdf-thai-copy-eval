// Apple Quartz 2D producer: CoreText layout drawn into a CGPDFContext.
//   swiftc -O quartz_pdf.swift -o quartz_pdf && ./quartz_pdf <out.pdf> <font> <corpus.txt>
import CoreGraphics
import CoreText
import Foundation

let pageW = 900.0, pageH = 1000.0, margin = 40.0, size = 16.0, step = 36.0

let args = CommandLine.arguments
guard args.count == 4 else {
    FileHandle.standardError.write("usage: quartz_pdf <out.pdf> <font> <corpus.txt>\n".data(using: .utf8)!)
    exit(2)
}
guard let descs = CTFontManagerCreateFontDescriptorsFromURL(URL(fileURLWithPath: args[2]) as CFURL) as? [CTFontDescriptor],
      let desc = descs.first else { fatalError("cannot load font \(args[2])") }
let font = CTFontCreateWithFontDescriptor(desc, size, nil)
let lines = try String(contentsOfFile: args[3], encoding: .utf8).split(separator: "\n").map(String.init)

var box = CGRect(x: 0, y: 0, width: pageW, height: pageH)
guard let ctx = CGContext(URL(fileURLWithPath: args[1]) as CFURL, mediaBox: &box, nil) else { fatalError("cannot create PDF") }
let linesPerPage = 25
for (i, line) in lines.enumerated() {
    if i % linesPerPage == 0 {
        if i > 0 { ctx.endPDFPage() }
        ctx.beginPDFPage(nil)
    }
    let attr = NSAttributedString(string: line, attributes: [NSAttributedString.Key(kCTFontAttributeName as String): font])
    ctx.textPosition = CGPoint(x: margin, y: pageH - (margin + size + step * Double(i % linesPerPage)))
    CTLineDraw(CTLineCreateWithAttributedString(attr), ctx)
}
if !lines.isEmpty { ctx.endPDFPage() }
ctx.closePDF()
