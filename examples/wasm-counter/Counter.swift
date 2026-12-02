// Original00–99 bitmap counter. Not SwiftUI, Apple glyphs or private Canvas input parity.
import CanvasPixels
nonisolated(unsafe) private var count: UInt32 = 0
nonisolated(unsafe) private var revision: UInt32 = 0
nonisolated(unsafe) private var sequence: UInt32 = 0
nonisolated(unsafe) private var armed: Int32 = 0
nonisolated(unsafe) private var scheme: UInt32 = 0

private func action(_ x: Double, _ y: Double) -> Int32 {
    guard y >= 23 && y < 38 else { return 0 }
    if x >= 2 && x < 21 { return -1 }
    if x >= 27 && x < 46 { return 1 }
    return 0
}
@_cdecl("canvas_width") public func canvasWidth() -> UInt32 { 48 }
@_cdecl("canvas_height") public func canvasHeight() -> UInt32 { 40 }
@_cdecl("canvas_value") public func canvasValue() -> UInt32 { count }
@_cdecl("canvas_revision") public func canvasRevision() -> UInt32 { revision }
@_cdecl("canvas_sequence") public func canvasSequence() -> UInt32 { sequence }
@_cdecl("canvas_pressed") public func canvasPressed() -> UInt32 { armed == 0 ? 0 : 1 }
@_cdecl("canvas_scheme") public func canvasScheme() -> UInt32 { scheme }
@_cdecl("canvas_set_scheme") public func canvasSetScheme(_ value: UInt32) -> Int32 {
    guard value <= 1 else { return -1 }
    scheme = value; return 0
}
@_cdecl("canvas_event") public func canvasEvent(_ kind: UInt32, _ serial: UInt32, _ expected: UInt32, _ x: Double, _ y: Double) -> Int32 {
    guard kind >= 1 && kind <= 3 else { return -1 }
    guard x.isFinite && y.isFinite else { return -2 }
    guard expected == revision else { return -3 }
    guard serial > sequence else { return -4 }
    let target = action(x,y)
    let activates = kind == 2 && armed != 0 && target == armed
    let changes = activates && ((target == 1 && count < 99) || (target == -1 && count > 0))
    guard !changes || revision < UInt32.max else { return -5 }
    sequence = serial
    if kind == 1 { armed = target } else { armed = 0 }
    if changes {
        if target == 1 { count += 1 } else { count -= 1 }
        revision += 1; return 1
    }
    return 0
}
private func glyph(_ digit: UInt32) -> UInt64 {
    switch digit {
    case 0: return 0b01110_10001_10001_10001_10001_10001_01110
    case 1: return 0b00100_01100_00100_00100_00100_00100_01110
    case 2: return 0b01110_10001_00001_00010_00100_01000_11111
    case 3: return 0b11110_00001_00001_01110_00001_00001_11110
    case 4: return 0b00010_00110_01010_10010_11111_00010_00010
    case 5: return 0b11111_10000_10000_11110_00001_00001_11110
    case 6: return 0b01110_10000_10000_11110_10001_10001_01110
    case 7: return 0b11111_00001_00010_00100_01000_01000_01000
    case 8: return 0b01110_10001_10001_01110_10001_10001_01110
    default: return 0b01110_10001_10001_01111_00001_00001_01110
    }
}
private func digitPixel(_ digit: UInt32, _ x: Int, _ y: Int) -> Bool {
    guard x >= 0 && x < 10 && y >= 0 && y < 14 else { return false }
    let shift = (6 - y / 2) * 5 + (4 - x / 2)
    return (glyph(digit) >> UInt64(shift)) & 1 == 1
}
@_cdecl("canvas_render") public func canvasRender(_ stride: UInt32) -> UInt32 {
    guard stride >= 192 && stride <= 256 else { return 0 }
    let p = canvas_pixels()!, row = Int(stride), dark = scheme == 1
    for y in 0..<40 {
        for x in 0..<48 {
            var r: UInt8 = dark ? 22 : 245, g: UInt8 = dark ? 24 : 246, b: UInt8 = dark ? 30 : 250
            let control = action(Double(x),Double(y))
            if control != 0 {
                r = dark ? 80 : 17; g = dark ? 150 : 99; b = dark ? 255 : 235
                if armed == control { r /= 2; g /= 2; b /= 2 }
                let minus = x >= 8 && x < 15 && y >= 30 && y < 32
                let plus = (x >= 33 && x < 40 && y >= 30 && y < 32) || (x >= 36 && x < 38 && y >= 27 && y < 35)
                if (control == -1 && minus) || (control == 1 && plus) { r = 255; g = 255; b = 255 }
            }
            if digitPixel(count / 10,x - 11,y - 3) || digitPixel(count % 10,x - 25,y - 3) {
                r = dark ? 235 : 20; g = dark ? 238 : 22; b = dark ? 245 : 28
            }
            let at = y * row + x * 4
            p[at] = r; p[at+1] = g; p[at+2] = b; p[at+3] = 255
        }
        for offset in 192..<row { p[y * row + offset] = 0xa5 }
    }
    return stride * 40
}
