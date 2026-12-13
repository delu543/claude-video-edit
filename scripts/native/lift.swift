import Vision
import AppKit
import CoreImage
// usage: lift <in.jpg|png> <out.png> [instance]
// Subject lift (macOS 14+, the same model as "Copy Subject" in Photos): cuts the foreground object(s) out of a
// photo, any kind of object, not only people. Writes an RGBA PNG cropped tight to the subject.
// instance: 0 = all foreground instances (default), k = only the k-th instance (1-based, largest first).
let args = CommandLine.arguments
guard args.count >= 3, let img = NSImage(contentsOfFile: args[1]) else { print("usage: lift in out.png [k]"); exit(2) }
var rect = NSRect(origin: .zero, size: img.size)
let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil)!
let req = VNGenerateForegroundInstanceMaskRequest()
let h = VNImageRequestHandler(cgImage: cg, options: [:])
do { try h.perform([req]) } catch { print("lift failed:", error); exit(1) }
guard let obs = req.results?.first, !obs.allInstances.isEmpty else { print("no subject found"); exit(3) }
var inst = obs.allInstances
let want = args.count > 3 ? Int(args[3]) ?? 0 : 0
if want > 0 {
  // order instances by mask area (largest first)
  var areas: [(Int, Int)] = []
  for i in inst {
    let mb = try! obs.generateScaledMaskForImage(forInstances: IndexSet(integer: i), from: h)
    CVPixelBufferLockBaseAddress(mb, .readOnly)
    let w = CVPixelBufferGetWidth(mb), hh = CVPixelBufferGetHeight(mb), rb = CVPixelBufferGetBytesPerRow(mb)
    let p = CVPixelBufferGetBaseAddress(mb)!.assumingMemoryBound(to: Float32.self)
    var n = 0
    for y in stride(from: 0, to: hh, by: 4) { for x in stride(from: 0, to: w, by: 4) { if p[y * rb / 4 + x] > 0.5 { n += 1 } } }
    CVPixelBufferUnlockBaseAddress(mb, .readOnly)
    areas.append((i, n))
  }
  areas.sort { $0.1 > $1.1 }
  if want <= areas.count { inst = IndexSet(integer: areas[want - 1].0) }
}
let out = try! obs.generateMaskedImage(ofInstances: inst, from: h, croppedToInstancesExtent: true)
let ci = CIImage(cvPixelBuffer: out)
let ctx = CIContext()
let res = ctx.createCGImage(ci, from: ci.extent)!
let rep = NSBitmapImageRep(cgImage: res)
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: args[2]))
print("lift", res.width, res.height, "instances", obs.allInstances.count)
