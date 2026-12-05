import Foundation
import CoreGraphics

typealias OwnedAsyncSnapshot = @convention(thin) (UnsafeRawPointer) async throws -> CGImage?

@inline(never)
func invokeOwnedAsyncSnapshot(_ descriptor: UnsafeRawPointer, _ selfPointer: UnsafeRawPointer) async throws -> CGImage? {
    precondition(MemoryLayout<OwnedAsyncSnapshot>.size == MemoryLayout<UnsafeRawPointer>.size)
    let function = unsafeBitCast(descriptor, to: OwnedAsyncSnapshot.self)
    return try await function(selfPointer)
}
