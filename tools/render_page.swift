import AppKit
import PDFKit
guard CommandLine.arguments.count == 4, let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1])), let number = Int(CommandLine.arguments[2]), let page = doc.page(at: number - 1) else { exit(1) }
let thumbnail = page.thumbnail(of: NSSize(width: 1800, height: 2520), for: .mediaBox)
guard let tiff = thumbnail.tiffRepresentation, let rep = NSBitmapImageRep(data:tiff), let output = rep.representation(using:.png, properties:[:]) else {exit(2)}
try output.write(to: URL(fileURLWithPath:CommandLine.arguments[3]))
