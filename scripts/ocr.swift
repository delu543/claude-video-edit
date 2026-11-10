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
  // v2.13: Vision may split one printed line into pieces (a link, a styled word) and list them out of order:
  // keep passing over the pieces until the phrase is used up, each continuation to the right or below
  var used = Set<Int>(); var progress = true
  while progress && !rest.isEmpty {
  progress = false
  for (oi, o) in obs.enumerated() {
    guard !used.contains(oi), let cand = o.topCandidates(1).first, !rest.isEmpty else { continue }
    if let last = boxes.last {
      let ob = o.boundingBox; let top = (1 - ob.maxY) * H, left = ob.minX * W
      let sameLine = abs(top - last[1]) < last[3] * 0.6
      if sameLine ? left < last[0] + last[2] - 4 : top < last[1] + last[3] * 0.5 { continue }
    }
    let line = norm(cand.string)
    // v2.13: compare without spaces -- OCR drops or adds them ("Base44to Wix"); map the match back to the line
    let lc = Array(line); var idx: [Int] = []; var ls = ""
    for (i, ch) in lc.enumerated() where ch != " " { idx.append(i); ls.append(ch) }
    let rs = rest.replacingOccurrences(of: " ", with: "")
    var k = rs.count
    var found: Range<String.Index>? = nil
    while k >= 3 {
      let pre = String(rs.prefix(k))
      // a continuation can only be the start of the next line (a looser match lands on the same words elsewhere)
      if let r = ls.range(of: pre), boxes.isEmpty || r.lowerBound == ls.startIndex { found = r; break }
      k -= 1
    }
    guard let r = found else { continue }
    let a0 = ls.distance(from: ls.startIndex, to: r.lowerBound), a1 = ls.distance(from: ls.startIndex, to: r.upperBound)
    if boxes.isEmpty == false || a1 == ls.count || k == rs.count {
      let lo = line.index(line.startIndex, offsetBy: idx[a0]), hi = line.index(line.startIndex, offsetBy: idx[a1 - 1] + 1)
      if let bb = try? cand.boundingBox(for: lo..<hi)?.boundingBox {
        boxes.append([bb.minX * W, (1 - bb.maxY) * H, bb.width * W, bb.height * H])
        // drop k non-space characters from the phrase
        var n = 0; var cut = rest.startIndex
        while cut < rest.endIndex && n < k { if rest[cut] != " " { n += 1 }; cut = rest.index(after: cut) }
        rest = String(rest[cut...]).trimmingCharacters(in: .whitespaces)
        used.insert(oi); progress = true
      }
    }
  }
  }
  out.append(boxes)
}
print(String(data: try! JSONSerialization.data(withJSONObject: out), encoding: .utf8)!)
