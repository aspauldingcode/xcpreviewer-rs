import LibreUI

// Constructed before any subtree override; resolution must occur while sampling.
private let capturedPrimary = Color.primary

private struct Demo: View {
    let showAccent: Bool
    var body: some View {
        ZStack {
            Color(Pixel(128,128,128))
            HStack(spacing: 4) {
                LeadingView(visible: showAccent)
                RoundedRectangle(cornerRadius: 4).fill(capturedPrimary)
                    .frame(width: 12, height: 16)
                    .environment(.colorScheme, .dark)
                    .environment(.colorScheme, .light)
                    .background(capturedPrimary)
            }
            HStack(spacing: 0) {
                Color.black.frame(width: 4,height: 4)
                Color.white.frame(width: 4,height: 4)
            }.frame(width: 8,height: 4)
        }.padding(4)
    }
}
private struct LeadingView: View {
    let visible: Bool
    var body: some View {
        if visible { capturedPrimary.frame(width: 12,height: 16).opacity(0.5) }
    }
}

// Original single-worker component; not a SwiftUI or private Canvas implementation.
import CanvasPixels
nonisolated(unsafe) private var value: UInt32 = 0
nonisolated(unsafe) private var revision: UInt32 = 0
nonisolated(unsafe) private var sequence: UInt32 = 0
nonisolated(unsafe) private var pressed = false

private func hit(_ x: Double, _ y: Double) -> Bool { x >= 8 && x < 40 && y >= 8 && y < 32 }
@_cdecl("canvas_set_scheme") public func canvasSetScheme(_ mode: UInt32) -> Int32 {
    guard let scheme = ColorScheme(rawValue: mode) else { return -1 }
    setRenderColorScheme(scheme); return 0
}
@_cdecl("canvas_scheme") public func canvasScheme() -> UInt32 { renderColorScheme.rawValue }

@_cdecl("canvas_width") public func canvasWidth() -> UInt32 { 48 }
@_cdecl("canvas_height") public func canvasHeight() -> UInt32 { 40 }
@_cdecl("canvas_value") public func canvasValue() -> UInt32 { value }
@_cdecl("canvas_revision") public func canvasRevision() -> UInt32 { revision }
@_cdecl("canvas_sequence") public func canvasSequence() -> UInt32 { sequence }
@_cdecl("canvas_pressed") public func canvasPressed() -> UInt32 { pressed ? 1 : 0 }

@_cdecl("canvas_event") public func canvasEvent(_ kind: UInt32, _ serial: UInt32, _ expected: UInt32, _ x: Double, _ y: Double) -> Int32 {
    guard kind >= 1 && kind <= 3 else { return -1 }
    guard x.isFinite && y.isFinite else { return -2 }
    guard expected == revision else { return -3 }
    guard serial > sequence else { return -4 }
    let activates = kind == 2 && pressed && hit(x,y)
    guard !activates || revision < UInt32.max else { return -5 }
    sequence = serial
    if kind == 1 { pressed = hit(x,y) }
    else { pressed = false }
    if activates { value ^= 1; revision += 1; return 1 }
    return 0
}

@_cdecl("canvas_render") public func canvasRender(_ stride: UInt32) -> UInt32 {
    guard stride >= 192 && stride <= 256 else { return 0 }
    let pointer = canvas_pixels()!, row = Int(stride)
    let view = Demo(showAccent: value == 0)
    let measured = view.sizeThatFits(Size(width: 48,height: 40))
    let bounds = Rect(0,0,measured.width,measured.height)
    for y in 0..<40 {
        for x in 0..<48 {
            let pixel = view._pixel(x,y,in:bounds), at = y * row + x * 4
            pointer[at] = pixel.r; pointer[at+1] = pixel.g
            pointer[at+2] = pixel.b; pointer[at+3] = pixel.a
        }
        for offset in 192..<row { pointer[y * row + offset] = 0xa5 }
    }
    return stride * 40
}
