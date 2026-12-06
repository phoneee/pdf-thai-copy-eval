// Batch PDFKit text extraction: reads PDF paths (one per line) on stdin,
// writes one JSON object {path: text} to stdout. Text = PDFPage.string per page, joined by "\n".
//   swiftc -O pdfkit_batch.swift -o pdfkit_batch
import Foundation
import PDFKit

var out: [String: String] = [:]
while let path = readLine() {
    guard !path.isEmpty else { continue }
    guard let doc = PDFDocument(url: URL(fileURLWithPath: path)) else {
        FileHandle.standardError.write("cannot open \(path)\n".data(using: .utf8)!)
        exit(1)
    }
    out[path] = (0..<doc.pageCount).map { doc.page(at: $0)?.string ?? "" }.joined(separator: "\n")
}
let data = try JSONSerialization.data(withJSONObject: out, options: [])
FileHandle.standardOutput.write(data)
