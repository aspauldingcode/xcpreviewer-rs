import Foundation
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
let anchor = symbol("PreviewsDeveloperTools", "$s22PreviewsDeveloperTools24IOSurfacePreviewViewableVMa", 0x84684)
let base = anchor.advanced(by: -0x84684)
func local(_ offset: Int) -> UnsafeMutableRawPointer {
    let p = base.advanced(by: offset)
    require(owned_symbol_offset(p) == offset && String(cString: owned_symbol_path(p)) == root + "PreviewsDeveloperTools.framework/Versions/A/PreviewsDeveloperTools", "local interface binding")
    return p
}
func relative(_ p: UnsafeRawPointer) -> UnsafeRawPointer {
    let n = p.load(as: Int32.self)
    require(n != 0 && abs(Int64(n)) < 0x200000, "relative reference bound")
    return p.advanced(by: Int(n))
}
func boundedName(_ p: UnsafeRawPointer) -> String {
    var bytes = [UInt8]()
    for i in 0..<256 {
        let b = p.load(fromByteOffset: i, as: UInt8.self)
        if b == 0 { return String(bytes: bytes, encoding: .utf8)! }
        bytes.append(b)
    }
    require(false, "field name bound"); return ""
}
let resolver = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "swift_getTypeByMangledNameInContext2")!
require(String(cString: owned_symbol_path(resolver)).hasSuffix("/libswiftCore.dylib"), "runtime type resolver")
typealias Resolve = @convention(thin) (UnsafeRawPointer, UInt, UnsafeRawPointer, UnsafeRawPointer?) -> UnsafeRawPointer?
let resolve = unsafeBitCast(resolver, to: Resolve.self)
for (label, offset, descriptorOffset) in [("archiver", 0x29308, 0xc40b0), ("support", 0x8c770, 0xc50d8)] {
    let metadata = unsafeBitCast(local(offset), to: Accessor.self)(0)
    require(metadata.load(as: UInt.self) == 512, "native struct metadata kind")
    let descriptor = metadata.load(fromByteOffset: 8, as: UnsafeRawPointer.self)
    require(descriptor == UnsafeRawPointer(local(descriptorOffset)), "native context descriptor")
    require(descriptor.load(as: UInt32.self) & 0x80 == 0, "nongeneric context")
    let count = Int(descriptor.load(fromByteOffset: 20, as: UInt32.self))
    let vector = Int(descriptor.load(fromByteOffset: 24, as: UInt32.self)) * 8
    require(count > 0 && count <= 8 && vector >= 16 && vector <= 256, "field layout bounds")
    let fields = relative(descriptor.advanced(by: 16))
    require(fields.load(fromByteOffset: 8, as: UInt16.self) == 0 && fields.load(fromByteOffset: 10, as: UInt16.self) == 12 && fields.load(fromByteOffset: 12, as: UInt32.self) == count, "struct field records")
    let witness = metadata.load(fromByteOffset: -8, as: UnsafeRawPointer.self)
    let size = witness.load(fromByteOffset: 64, as: UInt.self)
    let stride = witness.load(fromByteOffset: 72, as: UInt.self)
    require(size > 0 && size <= 4096 && stride >= size && stride <= 4096, "bounded native layout")
    var rows = [[String:Any]]()
    for i in 0..<count {
        let record = fields.advanced(by: 16 + i * 12)
        let name = boundedName(relative(record.advanced(by: 8)))
        let typeName = relative(record.advanced(by: 4))
        var length = 0
        while length < 512 {
            let b = typeName.load(fromByteOffset: length, as: UInt8.self)
            if b == 0 { break }
            length += b >= 1 && b <= 0x17 ? 5 : (b >= 0x18 && b <= 0x1f ? 9 : 1)
        }
        require(length > 0 && length < 512, "symbolic field type bound")
        guard let type = resolve(typeName, UInt(length), descriptor, nil) else { require(false, "field type resolution"); fatalError() }
        let fieldOffset = metadata.load(fromByteOffset: vector + i * 4, as: UInt32.self)
        require(fieldOffset < size, "field offset inside native struct")
        rows.append(["index":i,"name":name,"type":String(reflecting: unsafeBitCast(type,to:Any.Type.self)),"offset":fieldOffset])
    }
    emit(["event":"context-qualified", "context":label,"type":String(reflecting:unsafeBitCast(metadata,to:Any.Type.self)),"size":size,"stride":stride,"fields":rows,"context_value_constructed":false,"handoff_invoked":false])
}
let descriptor = UnsafeRawPointer(local(0xafbf0))
let entry = relative(descriptor)
require(entry == UnsafeRawPointer(local(0x266d8)), "current async witness descriptor entry")
let contextSize = descriptor.load(fromByteOffset: 4, as: UInt32.self)
require(contextSize >= 40 && contextSize <= 16384 && contextSize % 8 == 0, "async witness context size")
emit(["event":"completed","native_contexts_qualified":2,"async_context_size":contextSize,"witness_offset":0x266d8,"resume_offset":0x266f4,"context_value_constructed":false,"handoff_invoked":false,"frame_publication_verified":false])
