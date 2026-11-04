import AVFoundation
import Vision
import Foundation
let url = URL(fileURLWithPath: CommandLine.arguments[1])
let step = Double(CommandLine.arguments[2]) ?? 0.2
let asset = AVURLAsset(url: url)
let gen = AVAssetImageGenerator(asset: asset)
gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = CMTime(value: 1, timescale: 30)
gen.requestedTimeToleranceAfter = CMTime(value: 1, timescale: 30)
gen.maximumSize = CGSize(width: 540, height: 960)
let dur = CMTimeGetSeconds(asset.duration)
var out: [[String: Double]] = []
var t = 0.0
while t < dur {
  autoreleasepool {
    if let img = try? gen.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil) {
      let req = VNDetectFaceRectanglesRequest()
      let h = VNImageRequestHandler(cgImage: img, options: [:])
      try? h.perform([req])
      if let faces = req.results, let f = faces.max(by: { $0.boundingBox.width < $1.boundingBox.width }) {
        let b = f.boundingBox
        // normalized, origin top-left
        out.append(["t": t, "cx": Double(b.midX), "cy": Double(1 - b.midY), "w": Double(b.width), "h": Double(b.height)])
      }
    }
  }
  t += step
}
let data = try! JSONSerialization.data(withJSONObject: out)
FileManager.default.createFile(atPath: CommandLine.arguments[3], contents: data)
print("samples", out.count, "duration", dur)
