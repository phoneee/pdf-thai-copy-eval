// Apple PDFKit text extraction (the engine behind Preview/Safari copy).
//   swiftc -O pdfkit_text.swift -o pdfkit_text && ./pdfkit_text <file.pdf>
import Foundation
import PDFKit

guard CommandLine.arguments.count == 2,
      let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1])) else {
    FileHandle.standardError.write("usage: pdfkit_text <file.pdf>\n".data(using: .utf8)!)
    exit(2)
}
for i in 0..<doc.pageCount {
    print(doc.page(at: i)?.string ?? "")
}
