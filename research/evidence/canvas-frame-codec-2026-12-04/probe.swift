import Foundation
import CoreGraphics
import Darwin
func emit(_ row: [String: Any]) {
 let d=try! JSONSerialization.data(withJSONObject: row,options:[.sortedKeys])
 FileHandle.standardOutput.write(d);FileHandle.standardOutput.write(Data([10]))
}
let root="/Applications/Xcode.app/Contents/SharedFrameworks/"
let messaging=root+"PreviewsMessagingHost.framework/Versions/A/PreviewsMessagingHost"
guard let library=dlopen(messaging,RTLD_NOW|RTLD_LOCAL) else {fatalError(String(cString:dlerror()))}
for (name,expected) in [("PreviewsMessagingHost","9bfdeacec3883b08ab57650ea386b508"),("PreviewsFoundationHost","a0faa72b8a0938d5a63e574727e3a4fd")] {
 let path=root+name+".framework/Versions/A/"+name
 let found=(0..<owned_image_count()).filter {owned_image_path($0).map{String(cString:$0)==path} ?? false};precondition(found.count==1)
 let b=owned_image_uuid(found[0])!;let uuid=(0..<16).map{String(format:"%02x",b[$0])}.joined();precondition(uuid==expected)
}
func symbol(_ name:String,_ image:String,_ offset:UInt)->UnsafeMutableRawPointer {
 let f=dlsym(library,name)!;precondition(String(cString:owned_symbol_path(f))==root+image+".framework/Versions/A/"+image && owned_symbol_offset(f)==offset);return f
}
let producer=symbol("$s22PreviewsFoundationHost12PropertyListV22serializableDictionaryACSDySSypG_tcfC","PreviewsFoundationHost",0x640c8)
let decoder=symbol("$s21PreviewsMessagingHost16IOSurfacePayloadV17propertyListValueAC0a10FoundationC008PropertyG0V_tKcfC","PreviewsMessagingHost",0x6f220)
guard let propertyType=_typeByName("22PreviewsFoundationHost12PropertyListV"),let payloadType=_typeByName("21PreviewsMessagingHost16IOSurfacePayloadV") else {fatalError("type missing")}
func layout(_ type:Any.Type)->(UInt,UInt) {
 let m=unsafeBitCast(type,to:UnsafeRawPointer.self);let w=m.load(fromByteOffset:-8,as:UnsafeRawPointer.self);return(w.load(fromByteOffset:64,as:UInt.self),w.load(fromByteOffset:72,as:UInt.self))
}
let pl=layout(propertyType),payload=layout(payloadType);precondition(pl.0==8 && pl.1==8 && payload.0>32)
emit(["event":"qualified","property_list_size":pl.0,"payload_size":payload.0,"payload_stride":payload.1])
let baseline:[String:Any]=["surfaceID":UInt32(0),"scaleFactor":CGFloat(2),"width":CGFloat(3.5),"height":CGFloat(2),"selectableRegions":[Any]()]
var cases=[("baseline",baseline)]
for key in ["surfaceID","scaleFactor","width","height","selectableRegions"] {var d=baseline;d.removeValue(forKey:key);cases.append(("missing-"+key,d))}
var bad=baseline;bad["surfaceID"]="bad";cases.append(("string-surfaceID",bad))
var upper=baseline;upper["surfaceID"]=UInt32.max;cases.append(("max-surfaceID",upper))
var wrongScale=baseline;wrongScale["scaleFactor"]=Double(2);cases.append(("double-scaleFactor",wrongScale))
var nullRender=baseline;nullRender["renderPayload"]=NSNull();cases.append(("null-renderPayload",nullRender))
var wrongRender=baseline;wrongRender["renderPayload"]="bad";cases.append(("string-renderPayload",wrongRender))
for (name,input) in cases {
 func make<P>(_ type:P.Type) {
  let create=unsafeBitCast(producer,to:(@convention(thin)(consuming [String:Any])->P).self)
  let native=create(input)
  withUnsafePointer(to:native) { pointer in
   func decode<T>(_ type:T.Type) {
    let f=unsafeBitCast(decoder,to:(@convention(thin)(UnsafeRawPointer)throws->T).self)
    do {
     let value=try f(UnsafeRawPointer(pointer));var fields=[String:Any]()
     for child in Mirror(reflecting:value).children {
      let key=child.label ?? "unnamed"
      if let n=child.value as? UInt32 {fields[key]=n}
      else if let n=child.value as? CGFloat {fields[key]=Double(n)}
      else {let m=Mirror(reflecting:child.value);fields[key]=["style":String(describing:m.displayStyle),"children":m.children.count]}
     }
     emit(["event":"decoded","case":name,"fields":fields])
    } catch {emit(["event":"threw","case":name,"error_type":String(reflecting:Swift.type(of:error)),"error":String(describing:error)])}
   }
   _openExistential(payloadType,do:decode)
  }
 }
 _openExistential(propertyType,do:make)
}
emit(["event":"completed","cases":cases.count])
withExtendedLifetime(library) {}
