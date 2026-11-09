import Vision
import AppKit
// usage: ocr <png> <phrase>...   prints JSON [[x,y,w,h] per phrase in image pixels, top-left origin]
let path = CommandLine.arguments[1]
let phrases = Array(CommandLine.arguments.dropFirst(2))
let img = NSImage(contentsOfFile: path)!
var rect = NSRect(origin: .zero, size: img.size)
let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil)!
let W = Double(cg.width), H = Double(cg.height)
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.recognitionLanguages = ["zh-Hans", "zh-Hant", "en-US"]
req.usesLanguageCorrection = false
try! VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
let obs = req.results ?? []
func norm(_ s: String) -> String { s.replacingOccurrences(of: "“", with: "\"").replacingOccurrences(of: "”", with: "\"").replacingOccurrences(of: "「", with: "\"").replacingOccurrences(of: "」", with: "\"") }
var out: [[[Double]]] = []
for ph in phrases {
  // a phrase may wrap across lines: match the longest prefix on one line, continue with the rest on the next
  var rest = norm(ph); var boxes: [[Double]] = []
  for o in obs {
    guard let cand = o.topCandidates(1).first, !rest.isEmpty else { continue }
    let line = norm(cand.string)
    var k = rest.count
    var found: Range<String.Index>? = nil
    while k >= 3 {
      let pre = String(rest.prefix(k))
      // a continuation can only be the start of the next line (a looser match lands on the same words elsewhere)
      if let r = line.range(of: pre), boxes.isEmpty || r.lowerBound == line.startIndex { found = r; break }
      // allow the line to hold the head of the phrase only at its end
      k -= 1
    }
    guard let r = found else { continue }
    if boxes.isEmpty == false || r.upperBound == line.endIndex || k == rest.count {
      if let bb = try? cand.boundingBox(for: r)?.boundingBox {
        boxes.append([bb.minX * W, (1 - bb.maxY) * H, bb.width * W, bb.height * H])
        // English wraps at a space: without trimming it, the next line never matched and only line 1 was highlighted
        rest = String(rest.dropFirst(k)).trimmingCharacters(in: .whitespaces)
      }
    }
  }
  out.append(boxes)
}
print(String(data: try! JSONSerialization.data(withJSONObject: out), encoding: .utf8)!)
