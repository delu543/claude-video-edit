import Vision
import AppKit
let img = NSImage(contentsOfFile: CommandLine.arguments[1])!
var rect = NSRect(origin: .zero, size: img.size)
let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil)!
let req = VNRecognizeTextRequest(); req.recognitionLevel = .accurate; req.recognitionLanguages = ["zh-Hans","zh-Hant","en-US"]; req.usesLanguageCorrection = false
try! VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
for o in req.results ?? [] { let b = o.boundingBox; print(Int((1-b.maxY)*Double(cg.height)), Int(b.height*Double(cg.height)), o.topCandidates(1).first!.string) }
