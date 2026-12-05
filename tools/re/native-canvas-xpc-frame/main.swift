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
        require(cancels == 3,"three owned SDK connection cancellations")
        emit(["event":"native-cleaned","native_object_weak_zero":true,"sdk_cancel_calls":cancels])
    }
}

@main struct FrameWireMain {
    static func main() async throws {
        require(CommandLine.arguments.count == 3,"owned output/profile")
        let folder = URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
        let profile = CommandLine.arguments[2]
        let services = qualifyServices(profile == "bad-uuid")
        require(profile == "valid" || profile == "missing-id","declared profile")
        let consumer = qualify()
        let surface = owned_snapshot_surface_create()!
        let sid = owned_snapshot_surface_id(surface)
        require(sid != 0,"fresh owned surface")
        var input: [String:Any] = ["surfaceID":sid,"width":CGFloat(3),"height":CGFloat(2),"scaleFactor":CGFloat(1),"selectableRegions":[],"ownedFrameMarker":"wire-consumer-control","ownedData":Data([0x41,0,0x42,0xff])]
        if profile == "missing-id" { input.removeValue(forKey:"surfaceID") }
        let transport = OwnedNativeTransport(services)
        transport.send(input)
        let peer = owned_frame_peer_read()!
        require(!(peer["timed_out"] as! Bool) && (peer["peers"] as! Int)==1 && (peer["dictionaries"] as! Int)==1 && (peer["same_process"] as! NSNumber).boolValue,"actual same-process SDK receipt")
        let wire = peer["data"] as! Data
        let decoded = try PropertyListSerialization.propertyList(from:wire,format:nil) as! [String:Any]
        require(NSDictionary(dictionary:decoded).isEqual(to:input),"complete native wire dictionary semantics")
        try wire.write(to:folder.appendingPathComponent(profile+".bplist"))
        emit(["event":"wire-received","wire_bytes":wire.count,"complete_semantic_dictionary_equal":true,"same_process":true,"observed_dictionaries":1])
        var nativeFactoryThrew = false
        var snapshotCalls = 0
        do {
            var model: ModelStorage? = try makeModel(consumer,decoded)
            require(profile == "valid","missing ID must throw")
            weak var weakModel = model
            let image = try await invokeOwnedAsyncSnapshot(consumer.descriptor,model!.pointer)
            snapshotCalls += 1
            require(image != nil && image!.width==3 && image!.height==2 && image!.bytesPerRow==64,"native consumer snapshot shape")
            let data = image!.dataProvider!.data! as Data
            let expected = try Data(contentsOf:folder.appendingPathComponent("expected-snapshot.bin"))
            require(data==expected && data.count==128,"all native consumer provider bytes")
            model = nil;require(weakModel == nil,"native consumer typed model scope ended")
            try data.write(to:folder.appendingPathComponent("snapshot.bin"))
            emit(["event":"native-consumer","provider_bytes_equal":128,"typed_model_scope_ended":true])
        } catch {
            require(profile == "missing-id","unexpected native consumer failure")
            nativeFactoryThrew = true
            emit(["event":"native-factory-threw","snapshot_calls":0])
        }
        transport.close()
        owned_snapshot_surface_release(surface)
        require(owned_snapshot_surface_releases()==1,"owned surface reference released once")
        emit(["event":"completed","profile":profile,"native_snapshot_calls":snapshotCalls,"native_factory_threw":nativeFactoryThrew,"public_surface_owner_release_calls":1,"native_oneway_send_exercised":true,"public_sdk_receiver":true,"native_receiver_exercised":false,"production_frame_envelope_verified":false,"live_canvas_verified":false,"swiftui_rendering_verified":false])
    }
}
