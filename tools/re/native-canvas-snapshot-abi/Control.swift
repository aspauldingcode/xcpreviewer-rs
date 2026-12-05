import Foundation
import CoreGraphics
import Darwin

public enum OriginalControlError: Error { case expected }
public final class OriginalToken: @unchecked Sendable {
    public let fd: Int32
    public init() { fd = Darwin.open("/dev/null", O_RDONLY); precondition(fd >= 0) }
    deinit { owned_async_token_closed(Darwin.close(fd) == 0 ? 1 : 0) }
}
public struct OriginalAsyncModel: @unchecked Sendable {
    public let mode: UInt64
    private let token: OriginalToken
    public init(mode: UInt64, token: OriginalToken) { self.mode = mode; self.token = token }

    @_silgen_name("owned_original_async_snapshot")
    @inline(never)
    public func snapshot() async throws -> CGImage? {
        await Task.yield()
        precondition(fcntl(token.fd, F_GETFD) != -1)
        if mode == 1 { return nil }
        if mode == 2 { throw OriginalControlError.expected }
        precondition(mode == 0)
        let bytes = Data([0x19, 0x34, 0x56, 0xff])
        let provider = CGDataProvider(data: bytes as CFData)!
        return CGImage(width: 1, height: 1, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: 4,
                       space: CGColorSpace(name: CGColorSpace.sRGB)!,
                       bitmapInfo: CGBitmapInfo(rawValue: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue),
                       provider: provider, decode: nil, shouldInterpolate: false, intent: .defaultIntent)!
    }
}
