import Foundation
import CoreGraphics
import Darwin

func emit(_ value: [String: Any]) {
    FileHandle.standardOutput.write(try! JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]))
    FileHandle.standardOutput.write(Data([10]))
}
func require(_ condition: Bool, _ reason: String) {
    if !condition { emit(["event": "rejected", "reason": reason, "private_snapshot_invoked": false]); exit(65) }
}
final class WeakTokenBox {
    weak var value: OriginalToken?
    let fd: Int32
    init(_ value: OriginalToken) { self.value = value; fd = value.fd }
    func live() -> Bool { value != nil && fcntl(fd, F_GETFD) != -1 }
}
func makeControl(_ mode: UInt64) -> (UnsafeMutablePointer<OriginalAsyncModel>, WeakTokenBox) {
    let token = OriginalToken()
    let weak = WeakTokenBox(token)
    let pointer = UnsafeMutablePointer<OriginalAsyncModel>.allocate(capacity: 1)
    pointer.initialize(to: OriginalAsyncModel(mode: mode, token: token))
    return (pointer, weak)
}

@main
struct SnapshotABIControlMain {
    static func main() async {
        guard let descriptor = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "owned_original_async_snapshotTu"),
              let entry = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "owned_original_async_snapshot") else {
            emit(["event": "rejected", "reason": "original async symbols unavailable", "private_snapshot_invoked": false]); exit(65)
        }
        if CommandLine.arguments.contains("bad-entry") {
            require(owned_async_configure(descriptor, entry.advanced(by: 4)) == 0, "mismatch guard")
            emit(["event": "expected-entry-rejected", "private_snapshot_invoked": false]); exit(65)
        }
        require(owned_async_configure(descriptor, entry) == 1, "original descriptor shape")
        let contextSize = owned_async_context_size()
        emit(["event": "descriptor-qualified", "context_size": contextSize, "thin_function_bytes": MemoryLayout<OwnedAsyncSnapshot>.size, "private_snapshot_invoked": false])
        for mode in UInt64(0)...2 {
            let (model, weak) = makeControl(mode)
            require(weak.live(), "model token live before await")
            var returnedImage = false, returnedNil = false, threwExpected = false
            do {
                if let image = try await invokeOwnedAsyncSnapshot(owned_async_bridge_descriptor()!, UnsafeRawPointer(model)) {
                    require(mode == 0 && image.width == 1 && image.height == 1, "original image result")
                    let bytes = image.dataProvider!.data! as Data
                    require(bytes == Data([0x19, 0x34, 0x56, 0xff]), "complete original image bytes")
                    returnedImage = true
                } else {
                    require(mode == 1, "original nil result")
                    returnedNil = true
                }
            } catch OriginalControlError.expected {
                require(mode == 2, "original expected error")
                threwExpected = true
            } catch {
                emit(["event": "rejected", "reason": "unexpected original error", "private_snapshot_invoked": false]); exit(65)
            }
            require(weak.live(), "model token live after suspend/resume")
            model.deinitialize(count: 1); model.deallocate()
            errno = 0
            let closed = fcntl(weak.fd, F_GETFD) == -1 && errno == EBADF
            require(weak.value == nil && closed && owned_async_token_closes() == UInt32(mode + 1) && owned_async_token_deinits() == UInt32(mode + 1), "model token and descriptor release")
            emit(["event": "original-control", "mode": mode, "image": returnedImage, "nil": returnedNil,
                  "expected_error": threwExpected, "token_weak_zero": weak.value == nil, "descriptor_closed": closed,
                  "token_deinits": owned_async_token_deinits(), "descriptor_closes": owned_async_token_closes(),
                  "private_snapshot_invoked": false])
        }
        emit(["event": "completed", "original_async_cases": 3, "private_snapshot_invoked": false])
    }
}
