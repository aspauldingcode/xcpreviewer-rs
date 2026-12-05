// Concatenated after the current receiver metadata preflight, never standalone.
let services = "/System/Library/PrivateFrameworks/PreviewsServices.framework/Versions/A/PreviewsServices"
precondition(String(cString: owned_uv_initializer_encoding()) == "@24@0:8@16")
let uvInitializer = UnsafeMutableRawPointer(mutating: owned_uv_initializer()!)
precondition(String(cString: owned_symbol_path(uvInitializer)) == services && owned_symbol_offset(uvInitializer) == 0x1ef4)
let serviceImages = (0..<owned_image_count()).filter { String(cString: owned_image_path($0)) == services }
precondition(serviceImages.count == 1)
let serviceBytes = owned_image_uuid(serviceImages[0])!
precondition((0..<16).map { String(format: "%02x", serviceBytes[$0]) }.joined() == "72aa1cfd473a3cb8beaa1e3b28096636")
guard let lazyType = _typeByName("21PreviewsMessagingHost16LazyPropertyListO"),
      let replyType = _typeByName("21PreviewsMessagingHost14TransportReplyV"),
      let propertyType = _typeByName("22PreviewsFoundationHost12PropertyListV") else { fatalError("native value types") }
func valueLayout(_ type: Any.Type) -> (UInt, UInt) {
    let metadata = unsafeBitCast(type, to: UnsafeRawPointer.self)
    let values = metadata.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
    return (values.load(fromByteOffset: 64, as: UInt.self), values.load(fromByteOffset: 72, as: UInt.self))
}
precondition(valueLayout(lazyType) == (17, 24) && valueLayout(replyType).0 == 24 && valueLayout(propertyType) == (8, 8))
let lazyGetter = symbol("PreviewsMessagingHost", "$s21PreviewsMessagingHost16LazyPropertyListO08propertyF00a10FoundationC00eF0Vvg", 0x90400)
let destroyReceiver = values.load(fromByteOffset: 8, as: UnsafeMutableRawPointer.self)
precondition(owned_symbol_offset(destroyReceiver) == 0xe018)
let lazyMetadata = unsafeBitCast(lazyType, to: UnsafeRawPointer.self)
let lazyValues = lazyMetadata.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
typealias InitializeCopy = @convention(c) (UnsafeMutableRawPointer, UnsafeRawPointer, UnsafeRawPointer) -> UnsafeMutableRawPointer
let copyLazy = unsafeBitCast(lazyValues.load(fromByteOffset: 16, as: UnsafeRawPointer.self), to: InitializeCopy.self)
let errorReleaseSymbol = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "swift_errorRelease")!
precondition(String(cString: owned_symbol_path(errorReleaseSymbol)).hasSuffix("/libswiftCore.dylib"))
let errorRelease = unsafeBitCast(errorReleaseSymbol, to: (@convention(c) (UnsafeRawPointer) -> Void).self)

var events = [String]()
var retainedLazy: Any?
var copiedBytes: Data?
var expectedBytes = Data()
var relayCalls = 0
var probeDestructions = 0
final class RelayProbe {
    deinit { probeDestructions += 1; events.append("relay-context-destroyed") }
}
weak var weakProbe: RelayProbe?
weak var weakCarrier: AnyObject?

@_cdecl("owned_receiver_record")
func recordReceiver(_ value: UnsafeRawPointer?, _ reply: UnsafeRawPointer?, _ context: UnsafeRawPointer?) {
    precondition(value != nil && reply != nil && context != nil && retainedLazy == nil)
    let probe = Unmanaged<RelayProbe>.fromOpaque(context!).takeUnretainedValue()
    precondition(probe === weakProbe)
    func copy<L>(_ type: L.Type) -> Any {
        let destination = UnsafeMutablePointer<L>.allocate(capacity: 1)
        precondition(copyLazy(UnsafeMutableRawPointer(destination), value!, lazyMetadata) == UnsafeMutableRawPointer(destination))
        let owned = destination.move()
        destination.deallocate()
        return owned
    }
    let lazyCopy = _openExistential(lazyType, do: copy)
    let children = Array(Mirror(reflecting: lazyCopy).children)
    precondition(children.count == 1 && children[0].label == "serialized")
    let data = children[0].value as! Data
    precondition(data == expectedBytes)
    func replyIsNil<R>(_ type: R.Type) -> Bool {
        if case .none = reply!.load(as: Optional<R>.self) { return true }
        return false
    }
    precondition(_openExistential(replyType, do: replyIsNil))
    retainedLazy = lazyCopy
    copiedBytes = data
    relayCalls += 1
    events.append("relay")
}

let storage = UnsafeMutableRawPointer.allocate(byteCount: 16, alignment: 8)
func initializeOwnedRelay() {
    let probe = RelayProbe()
    weakProbe = probe
    storage.storeBytes(of: unsafeBitCast(owned_receiver_relay as @convention(c) () -> Void, to: UnsafeRawPointer.self), as: UnsafeRawPointer.self)
    storage.storeBytes(of: Unmanaged.passRetained(probe).toOpaque(), toByteOffset: 8, as: UnsafeMutableRawPointer.self)
}
initializeOwnedRelay()
precondition(weakProbe != nil && probeDestructions == 0)

let original: [String: Any] = ["owned": "receiver", "number": 7, "bytes": Data([0x41, 0, 0x42])]
let valid = try PropertyListSerialization.data(fromPropertyList: original, format: .binary, options: 0)
let array = try PropertyListSerialization.data(fromPropertyList: [1, 2], format: .binary, options: 0)
var releasedErrors = 0
for (name, bytes, shouldParse) in [("dictionary", valid, true), ("malformed-bytes", Data([0, 1]), false), ("array-root", array, false)] {
    expectedBytes = bytes
    let before = relayCalls
    events.append("before-" + name)
    autoreleasepool {
        let pointer = bytes.withUnsafeBytes { owned_uv_from_data($0.baseAddress, UInt($0.count))! }
        let carrier = Unmanaged<AnyObject>.fromOpaque(pointer).takeRetainedValue()
        weakCarrier = carrier
        precondition(weakCarrier != nil)
        withExtendedLifetime(carrier) {
            owned_receiver_oneway(receiverWitness.load(fromByteOffset: 8, as: UnsafeMutableRawPointer.self), pointer, receiver, storage)
        }
        precondition(relayCalls == before + 1 && events.last == "relay")
        events.append("returned-" + name)
    }
    precondition(weakCarrier == nil && copiedBytes == bytes && retainedLazy != nil)
    var accepted = false
    func parse<L>(_ type: L.Type) {
        let ownedLazy = retainedLazy! as! L
        func output<P>(_ type: P.Type) {
            let result = UnsafeMutablePointer<P>.allocate(capacity: 1)
            let failure = withUnsafePointer(to: ownedLazy) { owned_receiver_value_call(lazyGetter, nil, nil, $0, result) }
            if let failure {
                errorRelease(failure)
                releasedErrors += 1
                result.deallocate()
            } else {
                let property = result.move()
                result.deallocate()
                let dictionary = Mirror(reflecting: property).children.first { $0.value is [String: Any] }!.value as! [String: Any]
                precondition(NSDictionary(dictionary: dictionary).isEqual(to: original))
                accepted = true
            }
        }
        _openExistential(propertyType, do: output)
    }
    _openExistential(lazyType, do: parse)
    precondition(accepted == shouldParse)
    emit(["event": "delivered", "case": name, "relay_count": relayCalls, "serialized_hex": bytes.map { String(format: "%02x", $0) }.joined(),
          "native_lazy_parse_accepted": accepted, "carrier_weak_zero": weakCarrier == nil,
          "owned_lazy_and_bytes_survive_carrier": true, "reply_present": false])
    retainedLazy = nil
    copiedBytes = nil
}
precondition(weakProbe != nil && probeDestructions == 0 && relayCalls == 3 && releasedErrors == 2)
precondition(owned_receiver_value_call(destroyReceiver, storage, receiver, nil, nil) == nil)
storage.deallocate()
precondition(weakProbe == nil && probeDestructions == 1)
emit(["event": "completed", "relay_calls": relayCalls, "native_parse_errors_released": releasedErrors,
      "relay_context_weak_zero": weakProbe == nil, "relay_context_destructions": probeDestructions, "ordering": events,
      "receiver_setup": "Original layout-qualified closure pair; not the native DaemonConnection constructor",
      "live_canvas_verified": false, "xpc_endpoint_created": false])
