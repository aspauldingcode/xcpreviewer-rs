import SwiftUI
import Foundation
import CoreGraphics

@main struct PortablePaddingOracle {
    @MainActor static func main() throws {
        let root = URL(fileURLWithPath: CommandLine.arguments[1])
        var rows: [[String: Any]] = []
        for dark in [false, true] {
            for padding in [0, 1, 3, 8] {
                let content = ZStack {
                    Color(.sRGB, red: 0, green: 0, blue: 1, opacity: 1)
                    Color(.sRGB, red: 1, green: 0, blue: 0, opacity: 1)
                    Color(.sRGB, red: 0, green: 1, blue: 0, opacity: 1)
                }.frame(width: 17, height: 9).padding(CGFloat(padding))
                    .environment(\.colorScheme, dark ? .dark : .light)
                    .environment(\.displayScale, 1)
                let renderer = ImageRenderer(content: content)
                renderer.scale = 1
                renderer.isOpaque = false
                guard let image = renderer.cgImage else { throw Failure.noImage }
                let width = image.width, height = image.height, stride = width * 4
                var data = Data(count: stride * height)
                try data.withUnsafeMutableBytes { bytes in
                    guard let space = CGColorSpace(name: CGColorSpace.sRGB),
                          let context = CGContext(data: bytes.baseAddress, width: width, height: height,
                            bitsPerComponent: 8, bytesPerRow: stride, space: space,
                            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue)
                    else { throw Failure.noContext }
                    context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
                }
                let filename = "padding-\(padding)-\(dark ? "dark" : "light").rgba"
                try data.write(to: root.appendingPathComponent(filename))
                rows.append(["padding": padding, "scheme": dark ? "dark" : "light",
                             "width": width, "height": height, "file": filename])
            }
        }
        print(String(decoding: try JSONSerialization.data(withJSONObject: rows, options: [.sortedKeys]), as: UTF8.self))
    }
    enum Failure: Error { case noImage, noContext }
}
