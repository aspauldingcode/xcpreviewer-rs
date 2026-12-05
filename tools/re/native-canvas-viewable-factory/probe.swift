import Foundation
import CoreGraphics
import Darwin

func emit(_ value: [String: Any]) {
    FileHandle.standardOutput.write(try! JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]))
    FileHandle.standardOutput.write(Data([10]))
}
func require(_ condition: Bool, _ reason: String) {
    if !condition { emit(["event": "rejected", "reason": reason]); exit(65) }
}
let root = "/Applications/Xcode.app/Contents/SharedFrameworks/"
let uuids = ["PreviewsDeveloperTools": "ac0de0566185358f935d95ef39d06c0d", "PreviewsPipeline": "2365cab855d73d38babc5b8070efa886", "PreviewsMessagingHost": "9bfdeacec3883b08ab57650ea386b508", "PreviewsFoundationHost": "a0faa72b8a0938d5a63e574727e3a4fd"]
var libraries = [String: UnsafeMutableRawPointer]()
for name in uuids.keys.sorted() {
    let path = root + name + ".framework/Versions/A/" + name
    libraries[name] = dlopen(path, RTLD_NOW | RTLD_LOCAL)!
    let indices = (0..<owned_image_count()).filter { String(cString: owned_image_path($0)) == path }
    require(indices.count == 1, "loaded image count")
    let bytes = owned_image_uuid(indices[0])!
    let uuid = (0..<16).map { String(format: "%02x", bytes[$0]) }.joined()
    let expected = name == "PreviewsDeveloperTools" && CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : uuids[name]!
    if uuid != expected {
        emit(["event": "rejected", "reason": "loaded-image-uuid", "type_metadata_queried": false]); exit(65)
    }
}
func symbol(_ image: String, _ name: String, _ offset: UInt) -> UnsafeMutableRawPointer {
    let pointer = dlsym(libraries[image]!, name)!
    require(String(cString: owned_symbol_path(pointer)) == root + image + ".framework/Versions/A/" + image && owned_symbol_offset(pointer) == offset, "selected symbol binding")
    return pointer
}
typealias Accessor = @convention(c) (UInt) -> UnsafeRawPointer
let viewAccessor = symbol("PreviewsDeveloperTools", "$s22PreviewsDeveloperTools24IOSurfacePreviewViewableVMa", 0x84684)
let viewMetadata = unsafeBitCast(viewAccessor, to: Accessor.self)(0)
let viewType = unsafeBitCast(viewMetadata, to: Any.Type.self)
let geometryMetadata = unsafeBitCast(symbol("PreviewsPipeline", "$s16PreviewsPipeline15PreviewGeometryVMa", 0x4a61e0), to: Accessor.self)(0)
let geometryType = unsafeBitCast(geometryMetadata, to: Any.Type.self)
let propertyMetadata = unsafeBitCast(symbol("PreviewsFoundationHost", "$s22PreviewsFoundationHost12PropertyListVMa", 0xff234), to: Accessor.self)(0)
let propertyType = unsafeBitCast(propertyMetadata, to: Any.Type.self)
func layout(_ metadata: UnsafeRawPointer) -> [String: UInt] {
    let values = metadata.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
    let size = values.load(fromByteOffset: 64, as: UInt.self)
    let stride = values.load(fromByteOffset: 72, as: UInt.self)
    require(size > 0 && size <= 1024 && stride >= size && stride <= 1024, "bounded value layout")
    return ["size": size, "stride": stride]
}
require(layout(propertyMetadata) == ["size": 8, "stride": 8], "property layout")
let base = viewAccessor.advanced(by: -0x84684)
let factory = base.advanced(by: 0x8422c)
require(owned_symbol_offset(factory) == 0x8422c && String(cString: owned_symbol_path(factory)).hasSuffix("/PreviewsDeveloperTools"), "private factory binding")
let producer = symbol("PreviewsFoundationHost", "$s22PreviewsFoundationHost12PropertyListV22serializableDictionaryACSDySSypG_tcfC", 0x640c8)
let idGetter = symbol("PreviewsDeveloperTools", "$s22PreviewsDeveloperTools24IOSurfacePreviewViewableV9surfaceIDs6UInt32Vvg", 0x846bc)
let geometryGetter = symbol("PreviewsDeveloperTools", "$s22PreviewsDeveloperTools24IOSurfacePreviewViewableV15previewGeometry0A8Pipeline0eH0Vvg", 0x846c4)
let sizeGetter = symbol("PreviewsPipeline", "$s16PreviewsPipeline15PreviewGeometryV12sizeInPixelsSo6CGSizeVvg", 0x4a54e8)
let scaleGetter = symbol("PreviewsPipeline", "$s16PreviewsPipeline15PreviewGeometryV11scaleFactor12CoreGraphics7CGFloatVvg", 0x150614)
let radiusGetter = symbol("PreviewsPipeline", "$s16PreviewsPipeline15PreviewGeometryV12cornerRadius12CoreGraphics7CGFloatVvg", 0x4a54f8)
emit(["event": "qualified", "viewable_layout": layout(viewMetadata), "geometry_layout": layout(geometryMetadata), "factory_input": "borrowed PropertyList; factory copies before consuming decoder", "snapshot_invoked": false])

var resource: UnsafeMutableRawPointer? = owned_view_surface_create()!
let resourceID = owned_view_surface_id(resource!)
require(resourceID != 0, "owned public surface ID")
weak var weakInput: NSMutableData?
var weakBefore = 0, weakAfter = 0, weakEnded = 0
var factoryCalls = 0, successes = 0, failures = 0
func make<V>(_ type: V.Type, _ name: String) throws -> V {
    try autoreleasepool {
        func prepare<P>(_ type: P.Type) throws -> V {
            var probe: NSMutableData? = NSMutableData(length: 64)!
            weakInput = probe
            let scale: CGFloat = name == "scale1" ? 1 : 2
            var input: [String: Any] = ["surfaceID": name == "zero-id" ? UInt32(0) : resourceID,
                "width": CGFloat(name == "scale1" ? 6 : 3), "height": CGFloat(name == "scale1" ? 4 : 2),
                "scaleFactor": scale, "selectableRegions": [], "ownedLifetimeData": probe! as AnyObject]
            if name == "missing-id" { input.removeValue(forKey: "surfaceID") }
            let create = unsafeBitCast(producer, to: (@convention(thin) (consuming [String: Any]) -> P).self)
            let property = create(input)
            input.removeAll(); probe = nil
            require(weakInput != nil, "input weak positive before borrowed call"); weakBefore += 1
            let build = unsafeBitCast(factory, to: (@convention(thin) (borrowing P) throws -> V).self)
            return try withExtendedLifetime(property) {
                factoryCalls += 1
                do {
                    let model = try build(property)
                    require(weakInput != nil, "input still owned after borrowed factory"); weakAfter += 1
                    return model
                } catch {
                    require(weakInput != nil, "input still owned after throwing borrowed factory"); weakAfter += 1
                    throw error
                }
            }
        }
        return try _openExistential(propertyType, do: prepare)
    }
}
func run<V>(_ type: V.Type) {
    for name in ["scale2", "scale1", "zero-id", "missing-id"] {
        do {
            let model = try make(type, name)
            require(name != "missing-id", "missing ID must throw")
            require(weakInput == nil, "input scope ended before model use"); weakEnded += 1
            if name == "scale2" {
                owned_view_surface_release(resource!); resource = nil
            }
            let observedID = withUnsafePointer(to: model) { owned_view_id(idGetter, $0) }
            require(observedID == (name == "zero-id" ? 0 : resourceID), "native viewable stored ID")
            func geometry<G>(_ type: G.Type) {
                let output = UnsafeMutablePointer<G>.allocate(capacity: 1)
                withUnsafePointer(to: model) { owned_view_geometry(geometryGetter, $0, output) }
                let value = output.move(); output.deallocate()
                var size = [Double](repeating: 0, count: 2)
                var scale = 0.0, radius = 0.0
                withUnsafePointer(to: value) { pointer in
                    size.withUnsafeMutableBufferPointer { owned_view_size(sizeGetter, pointer, $0.baseAddress!) }
                    scale = owned_view_double(scaleGetter, pointer)
                    radius = owned_view_double(radiusGetter, pointer)
                }
                require(size == [6, 4] && scale == (name == "scale1" ? 1 : 2) && radius == 0, "native pixel geometry")
                emit(["event": "viewable-created", "case": name, "supplied_id_preserved": true,
                      "zero_id": observedID == 0, "size_in_pixels": size, "scale_factor": scale,
                      "corner_radius": radius, "input_weak_zero": weakInput == nil,
                      "public_surface_owner_release_calls": owned_view_surface_releases(), "snapshot_invoked": false])
            }
            _openExistential(geometryType, do: geometry)
            successes += 1
        } catch {
            require(name == "missing-id", "unexpected native factory error")
            failures += 1
        }
        if name == "missing-id" {
            require(weakInput == nil, "throwing input scope ended"); weakEnded += 1
            emit(["event": "viewable-threw", "case": name, "input_weak_zero": weakInput == nil])
        }
    }
}
_openExistential(viewType, do: run)
require(factoryCalls == 4 && successes == 3 && failures == 1 && weakBefore == 4 && weakAfter == 4 && weakEnded == 4 && owned_view_surface_releases() == 1, "completed factory and scope controls")
emit(["event": "completed", "native_factory_calls": factoryCalls, "successes": successes, "native_throws": failures,
      "weak_before": weakBefore, "weak_after_borrowed_call": weakAfter, "weak_scope_ended": weakEnded,
      "public_surface_owner_release_calls": owned_view_surface_releases(), "snapshot_invoked": false,
      "resource_binding_verified": false, "live_canvas_verified": false])
