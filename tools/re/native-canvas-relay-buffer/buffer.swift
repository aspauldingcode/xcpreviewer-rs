// Append after exact current receiver metadata and relay-field qualification.
let expectedType = ProcessInfo.processInfo.environment["LIBRE_CANVAS_EXPECT_RELAY_TYPE"] ?? "@Sendable (PreviewsMessagingHost.LazyPropertyList, Swift.Optional<PreviewsMessagingHost.TransportReply>) -> ()"
requireField(String(reflecting: resolvedType) == expectedType, "relay callable contract")
let servicePath = "/System/Library/PrivateFrameworks/PreviewsServices.framework/Versions/A/PreviewsServices"
requireField(String(cString: owned_uv_initializer_encoding()) == "@24@0:8@16", "carrier initializer encoding")
let initializer = UnsafeMutableRawPointer(mutating: owned_uv_initializer()!)
requireField(String(cString: owned_symbol_path(initializer)) == servicePath && owned_symbol_offset(initializer) == 0x1ef4, "carrier initializer binding")
let serviceImage = (0..<owned_image_count()).filter { String(cString: owned_image_path($0)) == servicePath }
requireField(serviceImage.count == 1, "carrier image count")
let serviceUUID = owned_image_uuid(serviceImage[0])!
requireField((0..<16).map { String(format: "%02x", serviceUUID[$0]) }.joined() == "72aa1cfd473a3cb8beaa1e3b28096636", "carrier loaded UUID")
let foundationPath = root + "PreviewsFoundationHost.framework/Versions/A/PreviewsFoundationHost"
libraries["PreviewsFoundationHost"] = dlopen(foundationPath, RTLD_NOW | RTLD_LOCAL)!
let foundationImage = (0..<owned_image_count()).filter { String(cString: owned_image_path($0)) == foundationPath }
requireField(foundationImage.count == 1, "foundation image count")
let foundationUUID = owned_image_uuid(foundationImage[0])!
requireField((0..<16).map { String(format: "%02x", foundationUUID[$0]) }.joined() == "a0faa72b8a0938d5a63e574727e3a4fd", "foundation loaded UUID")
let propertyAccessor = symbol("PreviewsFoundationHost", "$s22PreviewsFoundationHost12PropertyListVMa", 0xff234)
let propertyMetadata = unsafeBitCast(propertyAccessor, to: Accessor.self)(0)
let propertyType = unsafeBitCast(propertyMetadata, to: Any.Type.self)
let propertyValues = propertyMetadata.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
requireField(propertyValues.load(fromByteOffset: 64, as: UInt.self) == 8 && propertyValues.load(fromByteOffset: 72, as: UInt.self) == 8, "property output layout")
let lazyMetadata = unsafeBitCast(anchor, to: Accessor.self)(0)
let lazyValues = lazyMetadata.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
requireField(lazyValues.load(fromByteOffset: 64, as: UInt.self) == 17 && lazyValues.load(fromByteOffset: 72, as: UInt.self) == 24, "lazy layout")
requireField(lazyValues.load(fromByteOffset: 80, as: UInt32.self) & 255 == 7, "lazy alignment")
let copyValue = lazyValues.load(fromByteOffset: 16, as: UnsafeMutableRawPointer.self)
let destroyValue = lazyValues.load(fromByteOffset: 8, as: UnsafeMutableRawPointer.self)
fieldImage(copyValue, 0x90908)
fieldImage(destroyValue, 0x908b8)
let getCase = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "swift_getEnumCaseMultiPayload")!
requireField(String(cString: owned_symbol_path(getCase)).hasSuffix("/libswiftCore.dylib"), "enum discriminator runtime")
let lazyGetter = symbol("PreviewsMessagingHost", "$s21PreviewsMessagingHost16LazyPropertyListO08propertyF00a10FoundationC00eF0Vvg", 0x90400)
let releaseErrorSymbol = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "swift_errorRelease")!
requireField(String(cString: owned_symbol_path(releaseErrorSymbol)).hasSuffix("/libswiftCore.dylib"), "error release runtime")
let releaseError = unsafeBitCast(releaseErrorSymbol, to: (@convention(c) (UnsafeRawPointer) -> Void).self)
owned_buffer_configure(lazyMetadata, getCase, copyValue, destroyValue)
let storage = UnsafeMutableRawPointer.allocate(byteCount: 16, alignment: 8)
storage.storeBytes(of: owned_buffer_relay_address()!, as: UnsafeMutableRawPointer.self)
storage.storeBytes(of: UnsafeRawPointer?.none, toByteOffset: 8, as: UnsafeRawPointer?.self)
let original: [String: Any] = ["owned": "native-buffer", "number": 7, "payload": Data([0x41, 0, 0x42, 0xff]), "items": ["alpha", "beta"], "geometry": ["width": 2, "height": 1]]
weak var weakBufferCarrier: AnyObject?
var parseSuccesses = 0
var errorsReleased = 0
for (index, name) in ["dictionary", "malformed-bytes", "array-root"].enumerated() {
    let before = owned_buffer_count()
    autoreleasepool {
        var source: Data?
        if name == "dictionary" { source = try! PropertyListSerialization.data(fromPropertyList: original, format: .binary, options: 0) }
        else if name == "array-root" { source = try! PropertyListSerialization.data(fromPropertyList: [1, 2], format: .binary, options: 0) }
        else { source = Data([0, 1]) }
        let pointer = source!.withUnsafeBytes { owned_uv_from_data($0.baseAddress, UInt($0.count))! }
        source = nil
        let carrier = Unmanaged<AnyObject>.fromOpaque(pointer).takeRetainedValue()
        weakBufferCarrier = carrier
        requireField(weakBufferCarrier != nil, "carrier weak positive")
        withExtendedLifetime(carrier) {
            relayReceiveInvoked = true
            owned_buffer_oneway(receiverWitness.load(fromByteOffset: 8, as: UnsafeMutableRawPointer.self), pointer, receiver, storage)
        }
        requireField(owned_buffer_count() == before + 1 && owned_buffer_present() == 1, "synchronous owned capture")
    }
    requireField(weakBufferCarrier == nil && owned_buffer_case() == 1, "copied value after carrier scope")
    var accepted = false
    var parsed: [String: Any] = [:]
    func parse<P>(_ type: P.Type) {
        let output = UnsafeMutablePointer<P>.allocate(capacity: 1)
        let error = owned_buffer_getter(lazyGetter, owned_buffer_pointer()!, output)
        if let error {
            releaseError(error)
            errorsReleased += 1
            output.deallocate() // No initialized result on a throwing Swift getter.
        } else {
            let property = output.move()
            output.deallocate()
            let dictionary = Mirror(reflecting: property).children.first { $0.value is [String: Any] }!.value as! [String: Any]
            requireField(NSDictionary(dictionary: dictionary).isEqual(to: original), "complete native parsed dictionary")
            parsed = dictionary
            accepted = true
            parseSuccesses += 1
        }
    }
    _openExistential(propertyType, do: parse)
    requireField(accepted == (name == "dictionary"), "native parser outcome")
    if let payload = parsed.removeValue(forKey: "payload") as? Data {
        parsed["payload_hex"] = payload.map { String(format: "%02x", $0) }.joined()
    }
    owned_buffer_release()
    requireField(owned_buffer_present() == 0 && owned_buffer_destructions() == UInt32(index + 1), "native copy destroy and allocation release")
    emit(["event": "buffer-parsed", "case": name, "accepted": accepted, "dictionary": parsed,
          "callback_count": owned_buffer_count(), "native_copy_destructions": owned_buffer_destructions(),
          "carrier_weak_zero": weakBufferCarrier == nil, "copy_live_after_creator_and_receive_call": true,
          "native_error_releases": errorsReleased, "owned_copy_present_after_release": false])
}
let destroyReceiver = values.load(fromByteOffset: 8, as: UnsafeMutableRawPointer.self)
fieldImage(destroyReceiver, 0xe018)
owned_buffer_destroy_receiver(destroyReceiver, storage, receiver)
storage.deallocate()
requireField(parseSuccesses == 1 && errorsReleased == 2 && owned_buffer_destructions() == 3, "final native counts")
emit(["event": "buffer-completed", "native_captures": owned_buffer_count(), "native_parses": 3,
      "parse_successes": parseSuccesses, "native_errors_released": errorsReleased,
      "native_copy_destructions": owned_buffer_destructions(), "owned_copy_present": false,
      "stream_byte_parity_verified": false, "live_canvas_verified": false])
