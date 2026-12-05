// Deliberately does not interpret/copy the callback's Swift payload value.
let expectedRelayType = ProcessInfo.processInfo.environment["LIBRE_CANVAS_EXPECT_RELAY_TYPE"] ?? "@Sendable (PreviewsMessagingHost.LazyPropertyList, Swift.Optional<PreviewsMessagingHost.TransportReply>) -> ()"
requireField(String(reflecting: resolvedType) == expectedRelayType, "relay callable contract")
let servicesPath = "/System/Library/PrivateFrameworks/PreviewsServices.framework/Versions/A/PreviewsServices"
requireField(String(cString: owned_uv_initializer_encoding()) == "@24@0:8@16", "carrier initializer encoding")
let initializer = UnsafeMutableRawPointer(mutating: owned_uv_initializer()!)
requireField(String(cString: owned_symbol_path(initializer)) == servicesPath && owned_symbol_offset(initializer) == 0x1ef4, "carrier initializer binding")
let serviceImage = (0..<owned_image_count()).filter { String(cString: owned_image_path($0)) == servicesPath }
requireField(serviceImage.count == 1, "carrier image count")
let serviceUUID = owned_image_uuid(serviceImage[0])!
requireField((0..<16).map { String(format: "%02x", serviceUUID[$0]) }.joined() == "72aa1cfd473a3cb8beaa1e3b28096636", "carrier loaded UUID")
let lazyMetadata = unsafeBitCast(anchor, to: Accessor.self)(0)
let lazyWitness = lazyMetadata.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
requireField(lazyWitness.load(fromByteOffset: 64, as: UInt.self) == 17, "lazy value size")
let getCase = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "swift_getEnumCaseMultiPayload")!
requireField(String(cString: owned_symbol_path(getCase)).hasSuffix("/libswiftCore.dylib"), "enum discriminator runtime")
owned_scalar_configure(lazyMetadata, getCase)
let storage = UnsafeMutableRawPointer.allocate(byteCount: 16, alignment: 8)
storage.storeBytes(of: owned_scalar_relay_address()!, as: UnsafeMutableRawPointer.self)
storage.storeBytes(of: UnsafeRawPointer?.none, toByteOffset: 8, as: UnsafeRawPointer?.self)
let valid = try PropertyListSerialization.data(fromPropertyList: ["owned": "scalar-observer", "number": 7], format: .binary, options: 0)
let array = try PropertyListSerialization.data(fromPropertyList: [1, 2], format: .binary, options: 0)
weak var weakScalarCarrier: AnyObject?
for (index, input) in [("dictionary", valid), ("malformed-bytes", Data([0, 1])), ("array-root", array)].enumerated() {
    let before = owned_scalar_count()
    autoreleasepool {
        let pointer = input.1.withUnsafeBytes { owned_uv_from_data($0.baseAddress, UInt($0.count))! }
        let carrier = Unmanaged<AnyObject>.fromOpaque(pointer).takeRetainedValue()
        weakScalarCarrier = carrier
        requireField(weakScalarCarrier != nil, "carrier weak positive")
        withExtendedLifetime(carrier) {
            relayReceiveInvoked = true
            owned_scalar_oneway(receiverWitness.load(fromByteOffset: 8, as: UnsafeMutableRawPointer.self), pointer, receiver, storage)
        }
        requireField(owned_scalar_count() == before + 1, "synchronous single scalar callback")
    }
    emit(["event": "scalar-callback", "case": input.0, "count": owned_scalar_count(),
          "tag_byte_16": owned_scalar_tag(UInt32(index)), "native_enum_case": owned_scalar_case(UInt32(index)),
          "carrier_weak_zero": weakScalarCarrier == nil, "value_copied_or_reflected": false])
}
let destroy = values.load(fromByteOffset: 8, as: UnsafeMutableRawPointer.self)
requireField(owned_symbol_offset(destroy) == 0xe018, "receiver destroy binding")
owned_scalar_destroy(destroy, storage, receiver)
storage.deallocate()
emit(["event": "scalar-completed", "callback_count": owned_scalar_count(), "receive_invoked": true,
      "payload_bytes_verified": false, "lazy_parse_verified": false, "live_canvas_verified": false,
      "receiver_setup": "Original closure-pair setup; not native DaemonConnection construction"])
