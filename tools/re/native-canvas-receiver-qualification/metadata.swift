import Foundation
import Darwin

let root = "/Applications/Xcode.app/Contents/SharedFrameworks/"
let pins = [
    "PreviewsMessagingHost": "9bfdeacec3883b08ab57650ea386b508",
    "PreviewsPlatforms": "1b5d3d7d72f23dd8a31956d989c4bf0d"
]
var libraries = [String: UnsafeMutableRawPointer]()
var images = [String: String]()
func emit(_ value: [String: Any]) {
    let data = try! JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
    FileHandle.standardOutput.write(data + Data([10]))
}
for name in pins.keys.sorted() {
    let path = root + name + ".framework/Versions/A/" + name
    guard let library = dlopen(path, RTLD_NOW | RTLD_LOCAL) else { fatalError("load: " + name) }
    libraries[name] = library
    let indices = (0..<owned_image_count()).filter { String(cString: owned_image_path($0)) == path }
    precondition(indices.count == 1)
    let bytes = owned_image_uuid(indices[0])!
    let uuid = (0..<16).map { String(format: "%02x", bytes[$0]) }.joined()
    let expected = CommandLine.arguments.count > 1 && name == "PreviewsMessagingHost"
        ? CommandLine.arguments[1] : pins[name]!
    if uuid != expected {
        emit(["state": "rejected", "reason": "loaded-image-uuid", "image": name,
              "loaded_uuid": uuid, "receiver_metadata_queried": false])
        exit(65)
    }
    images[name] = uuid
}
func symbol(_ name: String, _ mangled: String, _ offset: UInt) -> UnsafeMutableRawPointer {
    let pointer = dlsym(libraries[name]!, mangled)!
    precondition(owned_symbol_offset(pointer) == offset)
    precondition(String(cString: owned_symbol_path(pointer)) == root + name + ".framework/Versions/A/" + name)
    return pointer
}
typealias Accessor = @convention(c) (UInt) -> UnsafeRawPointer
let role = unsafeBitCast(symbol("PreviewsPlatforms", "$s17PreviewsPlatforms16DaemonClientRoleVMa", 0x1e2a8), to: Accessor.self)(0)
let roleConformance = symbol("PreviewsPlatforms", "$s17PreviewsPlatforms16DaemonClientRoleV0A13MessagingHost0c10ConnectionE0AAMc", 0x43a90)
let witnessSymbol = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "swift_getWitnessTable")!
precondition(String(cString: owned_symbol_path(witnessSymbol)).hasSuffix("/libswiftCore.dylib"))
typealias Witness = @convention(c) (UnsafeRawPointer, UnsafeRawPointer, UnsafeRawPointer?) -> UnsafeRawPointer
let witness = unsafeBitCast(witnessSymbol, to: Witness.self)
func offsets(_ table: UnsafeRawPointer) -> [UInt] {
    (0..<3).map { owned_symbol_offset(table.load(fromByteOffset: $0 * 8, as: UnsafeMutableRawPointer.self)) }
}
let roleWitness = witness(roleConformance, role, nil)
precondition(offsets(roleWitness) == [0x43a90, 0x1d678, 0x1d744])
let anchor = symbol("PreviewsMessagingHost", "$s21PreviewsMessagingHost16LazyPropertyListOMa", 0x903c8)
let base = anchor.advanced(by: -0x903c8)
func local(_ offset: Int) -> UnsafeMutableRawPointer {
    let pointer = base.advanced(by: offset)
    precondition(owned_symbol_offset(pointer) == offset)
    precondition(String(cString: owned_symbol_path(pointer)).hasSuffix("/PreviewsMessagingHost"))
    return pointer
}
typealias Generic = @convention(c) (UInt, UnsafeRawPointer, UnsafeRawPointer, UnsafeRawPointer?) -> UnsafeRawPointer
let receiver = unsafeBitCast(local(0xdcb4), to: Generic.self)(0, role, roleWitness, nil)
precondition(receiver.load(as: UInt.self) == 512)
precondition(receiver.load(fromByteOffset: 16, as: UnsafeRawPointer.self) == role)
precondition(receiver.load(fromByteOffset: 24, as: UnsafeRawPointer.self) == roleWitness)
let values = receiver.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
let size = values.load(fromByteOffset: 64, as: UInt.self)
let stride = values.load(fromByteOffset: 72, as: UInt.self)
let alignment = (values.load(fromByteOffset: 80, as: UInt32.self) & 255) + 1
let fieldOffset = receiver.load(fromByteOffset: 32, as: UInt32.self)
precondition(size == 16 && stride == 16 && alignment == 8 && fieldOffset == 0)
let receiverWitness = witness(local(0xb8918), receiver, nil)
let entries = offsets(receiverWitness)
precondition(entries == [0xb8918, 0xd780, 0xd790])
emit(["state": "passed", "loaded_uuids": images, "receiver_size": size,
      "receiver_stride": stride, "receiver_alignment": alignment, "relay_field_offset": fieldOffset,
      "receiver_witness_offsets": entries.map { String($0, radix: 16) },
      "receiver_methods_invoked": false, "receiver_storage_initialized": false,
      "scope": "Native metadata/conformance qualification only; no message delivery or live Canvas"])
