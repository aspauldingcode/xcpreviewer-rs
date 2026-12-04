import Foundation
import Darwin
let path = "/Applications/Xcode.app/Contents/SharedFrameworks/PreviewsFoundationHost.framework/Versions/A/PreviewsFoundationHost"
guard let lib=dlopen(path,RTLD_NOW|RTLD_LOCAL) else { fatalError(String(cString:dlerror())) }
let symbols=["$s22PreviewsFoundationHost28ConcurrentInvalidationHandleCMa","$s22PreviewsFoundationHost28ConcurrentInvalidationHandleC4name11failureMode8callsiteACSSSg_AA018FulfillmentFailureI0OAA8CallsiteVtcfC"]
let expectedOffsets:[UInt] = [0x39810,0x3931c]
let matches=(0..<owned_image_count()).filter { owned_image_path($0).map { String(cString:$0)==path } ?? false }
precondition(matches.count==1,"selected image count")
let uuidBytes=owned_image_uuid(matches[0])!
let uuid=(0..<16).map { String(format:"%02x",uuidBytes[$0]) }.joined()
let expectedUUID=CommandLine.arguments.count>1 ? CommandLine.arguments[1] : "a0faa72b8a0938d5a63e574727e3a4fd"
if uuid != expectedUUID {
 let result:[String:Any] = ["state":"rejected","reason":"loaded-image-uuid","loaded_uuid":uuid,"type_metadata_queried":false]
 let data=try JSONSerialization.data(withJSONObject:result,options:[.sortedKeys]);FileHandle.standardOutput.write(data);FileHandle.standardOutput.write(Data([10]));exit(65)
}
for (index,name) in symbols.enumerated() {
 guard let symbol=dlsym(lib,name) else { fatalError("missing selected symbol") }
 precondition(String(cString:owned_symbol_path(symbol))==path && owned_symbol_offset(symbol)==expectedOffsets[index],"selected symbol binding")
}
var rows=[[String:Any]]()
for name in ["22PreviewsFoundationHost28ConcurrentInvalidationHandleC","22PreviewsFoundationHost17InvalidationTraceV","22PreviewsFoundationHost16CancelationTokenVyAA23ConcurrentTokenCallbackVG"] {
 guard let type = _typeByName(name) else { fatalError("selected native type unresolved: "+name) }
 let metadata=unsafeBitCast(type,to:UnsafeRawPointer.self)
 let witness=metadata.load(fromByteOffset:-8,as:UnsafeRawPointer.self)
 let size=witness.load(fromByteOffset:64,as:UInt.self),stride=witness.load(fromByteOffset:72,as:UInt.self)
 precondition(size>0 && size<=512 && stride>=size && stride<=512)
 rows.append(["type":name,"size":size,"stride":stride])
}
let result:[String:Any] = ["state":"passed","loaded_uuid":uuid,"selected_symbols_resolved":symbols.count,"types":rows,"callback_methods_invoked":false,"scope":"Owned native framework loading/type metadata only; no Canvas callback behavior"]
let bytes=try JSONSerialization.data(withJSONObject:result,options:[.sortedKeys]);FileHandle.standardOutput.write(bytes);FileHandle.standardOutput.write(Data([10]))
