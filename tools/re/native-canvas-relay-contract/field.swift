// Append after the pinned receiver metadata preflight. No receiver value exists.
var relayReceiveInvoked = false
func requireField(_ condition: Bool, _ reason: String) {
    if !condition { emit(["event": "rejected", "reason": reason, "receive_invoked": relayReceiveInvoked]); exit(65) }
}
func fieldImage(_ pointer: UnsafeRawPointer, _ expected: UInt) {
    requireField(String(cString: owned_symbol_path(UnsafeMutableRawPointer(mutating: pointer))) == root + "PreviewsMessagingHost.framework/Versions/A/PreviewsMessagingHost", "field image")
    requireField(owned_symbol_offset(UnsafeMutableRawPointer(mutating: pointer)) == expected, "field offset")
}
func relativeField(_ pointer: UnsafeRawPointer) -> UnsafeRawPointer {
    let displacement = pointer.load(as: Int32.self)
    requireField(displacement != 0 && abs(Int64(displacement)) < 0x200000, "relative field range")
    return pointer.advanced(by: Int(displacement))
}
let descriptor = receiver.load(fromByteOffset: 8, as: UnsafeRawPointer.self)
fieldImage(descriptor, 0xd4ee4)
let fieldDescriptor = relativeField(descriptor.advanced(by: 16))
fieldImage(fieldDescriptor, 0xd8b74)
requireField(fieldDescriptor.load(fromByteOffset: 8, as: UInt16.self) == 0, "struct field kind")
requireField(fieldDescriptor.load(fromByteOffset: 10, as: UInt16.self) == 12, "field record size")
requireField(fieldDescriptor.load(fromByteOffset: 12, as: UInt32.self) == 1, "single relay field")
let record = fieldDescriptor.advanced(by: 16)
let typeName = relativeField(record.advanced(by: 4))
let fieldName = relativeField(record.advanced(by: 8))
let expectedFieldName = Array("messageRelay".utf8) + [0]
requireField(expectedFieldName.enumerated().allSatisfy { fieldName.load(fromByteOffset: $0.offset, as: UInt8.self) == $0.element }, "relay field name")
// The ABI allows embedded zero bytes inside symbolic references; strlen is wrong.
var nameLength = 0
while nameLength < 512 {
    let byte = typeName.load(fromByteOffset: nameLength, as: UInt8.self)
    if byte == 0 { break }
    if byte >= 1 && byte <= 0x17 { nameLength += 5 }
    else if byte >= 0x18 && byte <= 0x1f { nameLength += 9 }
    else { nameLength += 1 }
}
requireField(nameLength > 0 && nameLength < 512, "bounded symbolic type name")
let resolveSymbol = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "swift_getTypeByMangledNameInContext2")!
requireField(String(cString: owned_symbol_path(resolveSymbol)).hasSuffix("/libswiftCore.dylib"), "resolver runtime image")
typealias ResolveField = @convention(thin) (UnsafeRawPointer, UInt, UnsafeRawPointer, UnsafeRawPointer) -> UnsafeRawPointer?
let resolveField = unsafeBitCast(resolveSymbol, to: ResolveField.self)
guard let fieldMetadata = resolveField(typeName, UInt(nameLength), descriptor, receiver.advanced(by: 16)) else {
    emit(["event": "rejected", "reason": "relay field type unresolved", "receive_invoked": false]); exit(65)
}
let resolvedType = unsafeBitCast(fieldMetadata, to: Any.Type.self)
emit(["event": "relay-field-contract", "field": "messageRelay", "field_offset": 0,
      "resolved_type": String(reflecting: resolvedType), "symbolic_name_bytes": nameLength,
      "receiver_storage_initialized": false, "receive_invoked": false,
      "scope": "Native metadata field resolution only; no callback argument copy or delivery"])
