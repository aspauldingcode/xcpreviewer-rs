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
guard let renderType=_typeByName("21PreviewsMessagingHost13RenderPayloadV") else {fatalError("render type missing")}
let renderDecoder=symbol("$s21PreviewsMessagingHost13RenderPayloadV17propertyListValueAC0a10FoundationC008PropertyG0V_tKcfC","PreviewsMessagingHost",0x68514)
precondition(layout(propertyType).0==8 && layout(payloadType).0==144 && layout(renderType).0==104)
emit(["event":"qualified","surface_size":layout(payloadType).0,"render_size":layout(renderType).0])
let renderEncoder=symbol("$s21PreviewsMessagingHost13RenderPayloadV17propertyListValue0a10FoundationC008PropertyG0Vvg","PreviewsMessagingHost",0x6829c)
let surfaceEncoder=symbol("$s21PreviewsMessagingHost16IOSurfacePayloadV17propertyListValue0a10FoundationC008PropertyG0Vvg","PreviewsMessagingHost",0x6ef54)
func input(_ mode:String)->[String:Any] {
 let bitmap:[String:Any]=["data":Data([0,0,255,255,0,255,0,255]),"width":Int(2),"height":Int(1),"bytesPerRow":Int(8),"bitmapInfo":UInt32(0x2002),"bitsPerComponent":Int(8),"bitsPerPixel":Int(32),"colorSpace":"kCGColorSpaceSRGB"]
 let region:[String:Any]=["path":"owned.root","rect":["x":CGFloat(0),"y":CGFloat(0),"width":CGFloat(1),"height":CGFloat(0.5)],"serializedAccessibilityElement":Data([0x41,0x42])]
 let render:[String:Any]=["bitmapDescription":bitmap,"selectableRegions":[region],"scaleFactor":CGFloat(2),"snapshotCornerRadius":Double(0.125)]
 if mode=="render" {return render}
 var surface:[String:Any]=["surfaceID":UInt32(0),"scaleFactor":CGFloat(2),"width":CGFloat(1),"height":CGFloat(0.5),"selectableRegions":[region]]
 if mode=="surface-full" {surface["renderPayload"]=render}
 return surface
}
func project(_ value:Any,_ depth:Int=0)->Any {
 precondition(depth<12)
 if value is NSNull{return NSNull()}
 if let v=value as? Data{return ["data_hex":v.map{String(format:"%02x",$0)}.joined(),"count":v.count]}
 if let v=value as? String{return v}
 if let v=value as? [String:Any] {return v.mapValues{project($0,depth+1)}}
 if let v=value as? NSNumber{return v}
 if let v=value as? CGRect{return ["x":Double(v.origin.x),"y":Double(v.origin.y),"width":Double(v.width),"height":Double(v.height)]}
 let m=Mirror(reflecting:value)
 if m.displayStyle == .optional{return m.children.first.map{project($0.value,depth+1)} ?? NSNull()}
 if m.displayStyle == .collection{return m.children.map{project($0.value,depth+1)}}
 var d=[String:Any]();for c in m.children {d[c.label ?? "unnamed"]=project(c.value,depth+1)};return d
}
var cases=0
for mode in ["render","surface-full","surface-nil"] {
 let selectedDecoder=mode=="render" ? renderDecoder:decoder
 let selectedEncoder=mode=="render" ? renderEncoder:surfaceEncoder
 func run<P>(_ type:P.Type) {
  let create=unsafeBitCast(producer,to:(@convention(thin)(consuming [String:Any])->P).self)
  var before:Any=NSNull()
  func makeEncoded()->P {
   var prepared=input(mode)
   let plist=create(prepared);prepared.removeAll()
   func encode<R>(_ type:R.Type)->P {
    let decode=unsafeBitCast(selectedDecoder,to:(@convention(thin)(consuming P)throws->R).self)
    let model=try! decode(plist);before=project(model)
    let result=UnsafeMutablePointer<P>.allocate(capacity:1)
    withUnsafePointer(to:model) { (selfPointer:UnsafePointer<R>)->Void in
     precondition(owned_encode_value(selectedEncoder,UnsafeRawPointer(selfPointer),UnsafeMutableRawPointer(result))==nil)
    }
    let encoded=result.move();result.deallocate();return encoded
   }
   if mode=="render" {return _openExistential(renderType,do:encode)}
   return _openExistential(payloadType,do:encode)
  }
  let encoded=makeEncoded()
  // Source input and native decoded model scopes have ended.
  let fields=Mirror(reflecting:encoded).children
  let dictionary=fields.first{ $0.value is [String:Any] }!.value as! [String:Any]
  emit(["event":"native-encoded","case":mode,"dictionary":project(dictionary),"input_model_scopes_ended":true])
  do {
   let bytes=try PropertyListSerialization.data(fromPropertyList:dictionary,format:.binary,options:0)
   let outputDirectory=URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
   try bytes.write(to:outputDirectory.appendingPathComponent(mode+".bplist"),options:.atomic)
   let parsed=try PropertyListSerialization.propertyList(from:bytes,options:[],format:nil) as! [String:Any]
   let reparsed=create(parsed)
   func check<R>(_ type:R.Type) {
    let decode=unsafeBitCast(selectedDecoder,to:(@convention(thin)(consuming P)throws->R).self)
    do {let value=try decode(reparsed);emit(["event":"roundtrip","case":mode,"before":before,"after":project(value),"binary_bytes":bytes.count,"magic":String(data:bytes.prefix(8),encoding:.utf8) ?? ""])}
    catch {emit(["event":"roundtrip-threw","case":mode,"error":String(describing:error)])}
   }
   if mode=="render" {_openExistential(renderType,do:check)}
   else {_openExistential(payloadType,do:check)}
   if mode=="surface-full" {
    var corrupt=parsed;corrupt.removeValue(forKey:"surfaceID")
    let invalid=create(corrupt)
    func reject<R>(_ type:R.Type) {
     let decode=unsafeBitCast(decoder,to:(@convention(thin)(consuming P)throws->R).self)
     do {_ = try decode(invalid);emit(["event":"negative-unexpected-success"])}
     catch {emit(["event":"encoded-required-field-threw","error":String(describing:error)])}
    }
    _openExistential(payloadType,do:reject)
   }
  } catch {emit(["event":"binary-serialization-threw","case":mode,"error":String(describing:error)])}
 }
 _openExistential(propertyType,do:run)
 cases += 1
}
emit(["event":"completed","model_cases":cases])
withExtendedLifetime(library) {}
