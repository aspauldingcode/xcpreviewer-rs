// Append after exact receiver metadata and relay-field qualification.
let expectedType = ProcessInfo.processInfo.environment["LIBRE_CANVAS_EXPECT_RELAY_TYPE"] ?? "@Sendable (PreviewsMessagingHost.LazyPropertyList, Swift.Optional<PreviewsMessagingHost.TransportReply>) -> ()"
requireField(String(reflecting: resolvedType) == expectedType, "relay callable contract")
let mode = ProcessInfo.processInfo.environment["LIBRE_CANVAS_REPLY_MODE"] ?? "unit"
requireField(mode == "unit" || mode == "drop", "supported reply mode")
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
let lazyMetadata = unsafeBitCast(anchor, to: Accessor.self)(0)
let replyAccessor = symbol("PreviewsMessagingHost", "$s21PreviewsMessagingHost14TransportReplyVMa", 0xaa248)
let replyMetadata = unsafeBitCast(replyAccessor, to: Accessor.self)(0)
let replyValues = replyMetadata.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
requireField(replyValues.load(fromByteOffset: 64, as: UInt.self) == 24 && replyValues.load(fromByteOffset: 72, as: UInt.self) == 24 && replyValues.load(fromByteOffset: 80, as: UInt32.self) & 255 == 7, "reply layout")
let copyReply = replyValues.load(fromByteOffset: 16, as: UnsafeMutableRawPointer.self)
let destroyReply = replyValues.load(fromByteOffset: 8, as: UnsafeMutableRawPointer.self)
fieldImage(copyReply, 0x52e20)
fieldImage(destroyReply, 0x52de0)
let getReplyTag = replyValues.load(fromByteOffset: 48, as: UnsafeMutableRawPointer.self)
requireField(String(cString: owned_symbol_path(getReplyTag)).hasSuffix("/PreviewsMessagingHost"), "reply optional tag image")
let getLazyCase = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "swift_getEnumCaseMultiPayload")!
requireField(String(cString: owned_symbol_path(getLazyCase)).hasSuffix("/libswiftCore.dylib"), "lazy discriminator runtime")
owned_reply_configure(lazyMetadata, getLazyCase, replyMetadata, getReplyTag, copyReply, destroyReply)
let unit = symbol("PreviewsMessagingHost", "$s21PreviewsMessagingHost14TransportReplyV4send8callsitey0a10FoundationC08CallsiteV_tF", 0xaa7b0)
let callsiteInit = symbol("PreviewsFoundationHost", "$s22PreviewsFoundationHost8CallsiteVyACs12StaticStringV_S2uAEtcfC", 0x9f114)
let callsiteAccessor = symbol("PreviewsFoundationHost", "$s22PreviewsFoundationHost8CallsiteVMa", 0x9fef0)
let callsiteMetadata = unsafeBitCast(callsiteAccessor, to: Accessor.self)(0)
let callsiteValues = callsiteMetadata.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
requireField(callsiteValues.load(fromByteOffset: 64, as: UInt.self) == 57 && callsiteValues.load(fromByteOffset: 72, as: UInt.self) == 64, "callsite layout")
requireField(callsiteValues.load(fromByteOffset: 80, as: UInt32.self) & 0x10000 == 0, "callsite is POD")
let storage = UnsafeMutableRawPointer.allocate(byteCount: 16, alignment: 8)
storage.storeBytes(of: owned_reply_relay_address()!, as: UnsafeMutableRawPointer.self)
storage.storeBytes(of: UnsafeRawPointer?.none, toByteOffset: 8, as: UnsafeRawPointer?.self)

var handlerFD: Int32 = -1
var contextDeinits = 0
var descriptorCloses = 0
final class HandlerProbe {
    init() {
        handlerFD = Darwin.open("/dev/null", O_RDONLY)
        requireField(handlerFD >= 0, "owned probe descriptor open")
    }
    deinit {
        if Darwin.close(handlerFD) == 0 { descriptorCloses += 1 }
        contextDeinits += 1
    }
}
weak var weakHandler: HandlerProbe?
weak var weakIncomingCarrier: AnyObject?
func captureReply() {
    autoreleasepool {
        let probe = HandlerProbe()
        weakHandler = probe
        owned_reply_expect_context(Unmanaged.passUnretained(probe).toOpaque())
        let data = try! PropertyListSerialization.data(fromPropertyList: ["owned": "reply-lifetime"], format: .binary, options: 0)
        let pointer = data.withUnsafeBytes { owned_uv_from_data($0.baseAddress, UInt($0.count))! }
        let carrier = Unmanaged<AnyObject>.fromOpaque(pointer).takeRetainedValue()
        weakIncomingCarrier = carrier
        requireField(weakIncomingCarrier != nil, "incoming carrier weak positive")
        withExtendedLifetime((carrier, probe)) {
            relayReceiveInvoked = true
            owned_reply_receive(receiverWitness.load(fromByteOffset: 16, as: UnsafeMutableRawPointer.self), pointer,
                                owned_reply_encoded_address()!, Unmanaged.passUnretained(probe).toOpaque(), receiver, storage)
        }
        requireField(owned_reply_captures() == 1 && owned_reply_present() == 1 && owned_reply_callbacks() == 0, "deferred native reply capture")
    }
}
captureReply()
let descriptorLiveBefore = fcntl(handlerFD, F_GETFD) != -1
requireField(weakHandler != nil && descriptorLiveBefore && contextDeinits == 0, "native reply retains handler context")
emit(["event": "reply-retained", "mode": mode, "handler_weak_live": weakHandler != nil,
      "descriptor_live": descriptorLiveBefore, "incoming_carrier_weak_live": weakIncomingCarrier != nil,
      "encoded_callbacks": owned_reply_callbacks()])
autoreleasepool {
    if mode == "unit" {
        let callsite = UnsafeMutableRawPointer.allocate(byteCount: 64, alignment: 8)
        owned_reply_callsite(callsiteInit, callsite)
        requireField(callsite.load(fromByteOffset: 24, as: UInt.self) == 1 && callsite.load(fromByteOffset: 32, as: UInt.self) == 1, "native callsite output")
        owned_reply_unit(unit, owned_reply_pointer()!, callsite)
        callsite.deallocate() // Guarded POD; no reference-valued fields.
        requireField(owned_reply_callbacks() == 1 && owned_reply_context_match() == 1 && owned_reply_payload_present() == 1 && owned_reply_error_present() == 0 && owned_reply_empty_dictionary() == 1 && owned_reply_carrier_identity() == 1, "native Unit encoded callback")
    } else {
        requireField(owned_reply_callbacks() == 0, "no send before drop")
    }
    emit(["event": "reply-action", "mode": mode, "encoded_callbacks": owned_reply_callbacks(),
          "handler_weak_live": weakHandler != nil, "payload_present": owned_reply_payload_present(),
          "error_present": owned_reply_error_present(), "empty_dictionary": owned_reply_empty_dictionary(),
          "context_match": owned_reply_context_match()])
    owned_reply_release()
    requireField(owned_reply_present() == 0 && owned_reply_destructions() == 1, "owned native reply destroyed")
}
errno = 0
let descriptorClosed = fcntl(handlerFD, F_GETFD) == -1 && errno == EBADF
requireField(weakHandler == nil && contextDeinits == 1 && descriptorCloses == 1 && descriptorClosed, "handler context and descriptor released")
requireField(owned_reply_callbacks() == (mode == "unit" ? 1 : 0), "bounded callback count after destruction")
let destroyReceiver = values.load(fromByteOffset: 8, as: UnsafeMutableRawPointer.self)
fieldImage(destroyReceiver, 0xe018)
owned_reply_destroy_receiver(destroyReceiver, storage, receiver)
storage.deallocate()
emit(["event": "reply-completed", "mode": mode, "captures": owned_reply_captures(),
      "native_reply_destructions": owned_reply_destructions(), "encoded_callbacks": owned_reply_callbacks(),
      "handler_weak_zero": weakHandler == nil, "context_deinits": contextDeinits,
      "descriptor_closes": descriptorCloses, "descriptor_closed": descriptorClosed,
      "incoming_carrier_weak_zero": weakIncomingCarrier == nil, "live_canvas_verified": false,
      "eventual_quiescence_verified": false])
