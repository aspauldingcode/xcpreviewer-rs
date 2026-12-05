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
struct Bindings {
    let viewType: Any.Type
    let propertyType: Any.Type
    let producer: UnsafeMutableRawPointer
    let factory: UnsafeMutableRawPointer
    let descriptor: UnsafeRawPointer
}
func qualify() -> Bindings {
    let root = "/Applications/Xcode.app/Contents/SharedFrameworks/"
    let uuids = ["PreviewsDeveloperTools": "ac0de0566185358f935d95ef39d06c0d", "PreviewsPipeline": "2365cab855d73d38babc5b8070efa886", "PreviewsMessagingHost": "9bfdeacec3883b08ab57650ea386b508", "PreviewsFoundationHost": "a0faa72b8a0938d5a63e574727e3a4fd"]
    var libraries = [String: UnsafeMutableRawPointer]()
    for name in uuids.keys.sorted() {
        let path = root + name + ".framework/Versions/A/" + name
        guard let library = dlopen(path, RTLD_NOW | RTLD_LOCAL) else { require(false, "image load"); fatalError() }
        libraries[name] = library
        let indices = (0..<owned_image_count()).filter { String(cString: owned_image_path($0)) == path }
        require(indices.count == 1, "loaded image count")
        let bytes = owned_image_uuid(indices[0])!
        let uuid = (0..<16).map { String(format: "%02x", bytes[$0]) }.joined()
        let expected = name == "PreviewsDeveloperTools" && CommandLine.arguments.contains("bad-uuid") ? String(repeating: "0", count: 32) : uuids[name]!
        if uuid != expected {
            emit(["event": "rejected", "reason": "loaded-image-uuid", "native_snapshot_calls": 0, "type_metadata_queried": false]); exit(65)
        }
    }
    func symbol(_ image: String, _ name: String, _ offset: UInt) -> UnsafeMutableRawPointer {
        let pointer = dlsym(libraries[image]!, name)!
        require(String(cString: owned_symbol_path(pointer)) == root + image + ".framework/Versions/A/" + image && owned_symbol_offset(pointer) == offset, "selected symbol binding")
        return pointer
    }
    typealias Accessor = @convention(c) (UInt) -> UnsafeRawPointer
    let accessor = symbol("PreviewsDeveloperTools", "$s22PreviewsDeveloperTools24IOSurfacePreviewViewableVMa", 0x84684)
    let viewMetadata = unsafeBitCast(accessor, to: Accessor.self)(0)
    let propertyMetadata = unsafeBitCast(symbol("PreviewsFoundationHost", "$s22PreviewsFoundationHost12PropertyListVMa", 0xff234), to: Accessor.self)(0)
    func layout(_ metadata: UnsafeRawPointer) -> [UInt] {
        let witness = metadata.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
        return [witness.load(fromByteOffset: 64, as: UInt.self), witness.load(fromByteOffset: 72, as: UInt.self)]
    }
    require(layout(viewMetadata) == [48,48] && layout(propertyMetadata) == [8,8], "current value layout")
    let producer = symbol("PreviewsFoundationHost", "$s22PreviewsFoundationHost12PropertyListV22serializableDictionaryACSDySSypG_tcfC", 0x640c8)
    let base = accessor.advanced(by: -0x84684)
    let factory = base.advanced(by: 0x8422c)
    require(owned_symbol_offset(factory) == 0x8422c && String(cString: owned_symbol_path(factory)).hasSuffix("/PreviewsDeveloperTools"), "factory binding")
    let descriptor = symbol("PreviewsDeveloperTools", "$s22PreviewsDeveloperTools24IOSurfacePreviewViewableV8snapshotSo10CGImageRefaSgyYaKFTu", 0xb3b38)
    let entry = base.advanced(by: 0x84bec)
    require(owned_async_configure(descriptor, entry) == 1 && owned_async_context_size() >= 48, "snapshot async descriptor")
    require(owned_snapshot_initializer_qualify() == 1, "current IOSurface initializer signature")
    let imp = owned_snapshot_initializer_imp()!
    let path = String(cString: owned_symbol_path(imp))
    let images = (0..<owned_image_count()).filter { String(cString: owned_image_path($0)) == path }
    require(images.count == 1 && path.hasSuffix("/IOSurface.framework/Versions/A/IOSurface"), "IOSurface implementation image")
    let bytes = owned_image_uuid(images[0])!
    let uuid = (0..<16).map { String(format:"%02x", bytes[$0]) }.joined()
    emit(["event":"qualified", "async_context_size":owned_async_context_size(), "snapshot_descriptor_offset":0xb3b38,
          "snapshot_entry_offset":0x84bec, "initializer_image":path, "initializer_uuid":uuid,
          "initializer_offset":owned_symbol_offset(imp), "native_snapshot_calls":0])
    return Bindings(viewType: unsafeBitCast(viewMetadata, to: Any.Type.self), propertyType: unsafeBitCast(propertyMetadata, to: Any.Type.self), producer: producer, factory: factory, descriptor: owned_async_bridge_descriptor()!)
}
final class ModelStorage {
    let pointer: UnsafeRawPointer
    private let release: () -> Void
    init<V>(_ value: consuming V) {
        let typed = UnsafeMutablePointer<V>.allocate(capacity: 1)
        typed.initialize(to: value)
        pointer = UnsafeRawPointer(typed)
        release = { typed.deinitialize(count: 1); typed.deallocate() }
    }
    deinit { release() }
}
func makeModel(_ bindings: Bindings, _ input: [String:Any]) throws -> ModelStorage {
    func view<V>(_ type: V.Type) throws -> ModelStorage {
        func property<P>(_ type: P.Type) throws -> ModelStorage {
            let produce = unsafeBitCast(bindings.producer, to: (@convention(thin) (consuming [String:Any]) -> P).self)
            let p = produce(input)
            let create = unsafeBitCast(bindings.factory, to: (@convention(thin) (borrowing P) throws -> V).self)
            return ModelStorage(try create(p))
        }
        return try _openExistential(bindings.propertyType, do: property)
    }
    return try _openExistential(bindings.viewType, do: view)
}
