import Foundation
import Darwin
import CoreGraphics

final class NativeWeak {
    weak var object: AnyObject?
    init(_ pointer: UnsafeRawPointer) { object = Unmanaged<AnyObject>.fromOpaque(pointer).takeUnretainedValue() }
}
struct ServiceBindings {
    let base: UnsafeMutableRawPointer
    func local(_ offset: Int) -> UnsafeMutableRawPointer {
        let p = base.advanced(by: offset)
        require(owned_symbol_offset(p) == offset && String(cString: owned_symbol_path(p)) == "/System/Library/PrivateFrameworks/PreviewsServices.framework/Versions/A/PreviewsServices", "current Services entry binding")
        return p
    }
}
func qualifyServices(_ bad: Bool) -> ServiceBindings {
    let path = "/System/Library/PrivateFrameworks/PreviewsServices.framework/Versions/A/PreviewsServices"
    let library = dlopen(path, RTLD_NOW | RTLD_LOCAL)!
    let indices = (0..<owned_image_count()).filter { String(cString: owned_image_path($0)) == path }
    require(indices.count == 1, "loaded Services image")
    let bytes = owned_image_uuid(indices[0])!
    let uuid = (0..<16).map { String(format:"%02x",bytes[$0]) }.joined()
    if uuid != (bad ? String(repeating:"0",count:32) : "72aa1cfd473a3cb8beaa1e3b28096636") {
        emit(["event":"rejected","reason":"loaded-services-uuid","native_transport_invoked":false,"type_metadata_queried":false]);exit(65)
    }
    let anchor = dlsym(library,"$s16PreviewsServices0A17ServiceConnectionCMa")!
    require(owned_symbol_offset(anchor) == 0x4554 && String(cString:owned_symbol_path(anchor)) == path,"current Services anchor")
    let base = anchor.advanced(by:-0x4554)
    for (offset, name) in [(0x34604668, "xpc_connection_activate"), (0x34604670, "xpc_connection_cancel")] {
        let actual = base.advanced(by:offset).load(as:UnsafeRawPointer.self)
        let expected = dlsym(UnsafeMutableRawPointer(bitPattern:-2),name)!
        require(actual == UnsafeRawPointer(expected),"dyld-resolved native XPC operation slot")
    }
    return ServiceBindings(base:base)
}
final class OwnedNativeTransport {
    let bindings: ServiceBindings
    let weak: NativeWeak
    private var instance: UnsafeMutableRawPointer?
    init(_ bindings: ServiceBindings) {
        self.bindings = bindings
        typealias Accessor = @convention(c) (UInt) -> UnsafeRawPointer
        let metadata = unsafeBitCast(bindings.local(0x9a2c),to:Accessor.self)(0)
        let cls = NSClassFromString("_TtC16PreviewsServices13XPCConnection")!
        require(unsafeBitCast(cls,to:UnsafeRawPointer.self) == metadata,"actual native XPC class metadata")
        require(owned_frame_uv_qualify() == 1,"current UV dictionary constructor signature")
        let uvInitializer = owned_frame_uv_initializer()!
        require(String(cString:owned_symbol_path(uvInitializer)) == "/System/Library/PrivateFrameworks/PreviewsServices.framework/Versions/A/PreviewsServices","UV initializer implementation image")
        let raw = owned_frame_peer_create()!
        let allocate = dlsym(UnsafeMutableRawPointer(bitPattern:-2),"swift_allocObject")!
        typealias Allocate = @convention(c) (UnsafeRawPointer, UInt, UInt) -> UnsafeMutableRawPointer
        require(owned_class_size(metadata) == 112,"native class size before allocation")
        let object = unsafeBitCast(allocate,to:Allocate.self)(metadata,112,7)
        require(owned_object_size(object) == 112,"native XPC class allocation size")
        let returned = owned_swift_scalar(bindings.local(0xaca4),raw,nil,nil,nil,object)
        require(returned == UInt(bitPattern:object),"real native raw initializer result")
        require(object.load(fromByteOffset:16,as:UnsafeRawPointer.self) == UnsafeRawPointer(raw),"native raw peer retained in field")
        require((24..<112).allSatisfy { object.load(fromByteOffset:$0,as:UInt8.self)==0 },"native initialized nil receiver/handlers")
        instance = object;weak = NativeWeak(object)
        owned_frame_obj_release(raw)
        require(weak.object != nil,"native object weak positive")
        emit(["event":"native-initialized","class_size":112,"real_raw_constructor":true,"uv_dictionary_initializer_offset":owned_symbol_offset(uvInitializer)])
        require(owned_swift_call(bindings.local(0x50b8),nil,nil,object,nil)==nil,"native activate")
        emit(["event":"native-activated"])
    }
    func send(_ input: [String:Any]) {
        let uv = owned_frame_uv_create(input)!
        require(owned_swift_call(bindings.local(0x50ec),uv,nil,instance!,nil)==nil,"native one-way send")
        owned_frame_obj_release(uv)
        emit(["event":"native-send-returned"])
    }
    func close() {
        require(instance != nil && weak.object != nil,"native live before invalidation")
        let object = instance!
        require(owned_swift_call(bindings.local(0x4df4),nil,nil,object,nil)==nil,"native invalidate")
        let release = dlsym(UnsafeMutableRawPointer(bitPattern:-2),"swift_release")!
        unsafeBitCast(release,to:(@convention(c)(UnsafeRawPointer)->Void).self)(object)
        instance = nil
        for _ in 0..<100 { if weak.object == nil { break }; usleep(10000) }
        require(weak.object == nil,"native object weak zero after release")
        let cancels = owned_frame_peer_close()
        require(cancels >= 2 && cancels <= 3,"only owned SDK connection cancellations")
        emit(["event":"native-cleaned","native_object_weak_zero":true,"sdk_cancel_calls":cancels])
    }
}
