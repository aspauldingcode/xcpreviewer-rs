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
let pixels=Data([0,0,255,255,0,255,0,255])
let bitmap:[String:Any]=["data":pixels,"width":Int(2),"height":Int(1),"bytesPerRow":Int(8),"bitmapInfo":UInt32(0x2002),"bitsPerComponent":Int(8),"bitsPerPixel":Int(32),"colorSpace":"kCGColorSpaceSRGB"]
let render:[String:Any]=["bitmapDescription":bitmap,"selectableRegions":[Any](),"snapshotCornerRadius":Double(0.125),"scaleFactor":CGFloat(2)]
let outer:[String:Any]=["surfaceID":UInt32(0),"width":CGFloat(1),"height":CGFloat(0.5),"scaleFactor":CGFloat(2),"selectableRegions":[Any](),"renderPayload":render]
var missingBitmap=bitmap;missingBitmap.removeValue(forKey:"data")
var badRender=render;badRender["bitmapDescription"]=missingBitmap
var badOuter=outer;badOuter["renderPayload"]=badRender
let region:[String:Any]=["path":"owned.root","rect":["x":CGFloat(0),"y":CGFloat(0),"width":CGFloat(1),"height":CGFloat(0.5)],"serializedAccessibilityElement":Data([0x41,0x42])]
var regionRender=render;regionRender["selectableRegions"]=[region]
var regionOuter=outer;regionOuter["selectableRegions"]=[region];regionOuter["renderPayload"]=regionRender
var wrongOuter=outer;wrongOuter["scaleFactor"]="bad"
let cases:[(String,String,[String:Any],Bool)]=[
 ("surface-typed-valid","surface",outer,false),("surface-wire-valid","surface",outer,true),
 ("render-typed-valid","render",render,false),("render-wire-valid","render",render,true),
 ("render-wire-missing-data","render",badRender,true),("surface-wire-missing-data","surface",badOuter,true),
 ("surface-wire-regions","surface",regionOuter,true),("surface-wire-bad-scale","surface",wrongOuter,true),
 ("input-lifetime-success","surface",outer,false),("input-lifetime-error","surface",wrongOuter,false)]
func project(_ value:Any,_ depth:Int=0)->Any {
 precondition(depth<10)
 if let v=value as? Data{return ["data_hex":v.map{String(format:"%02x",$0)}.joined(),"count":v.count]}
 if let v=value as? String{return v}
 if let v=value as? UInt32{return v}
 if let v=value as? Int{return v}
 if let v=value as? CGFloat{return Double(v)}
 if let v=value as? Double{return v}
 if let v=value as? CGRect{return ["x":Double(v.origin.x),"y":Double(v.origin.y),"width":Double(v.width),"height":Double(v.height)]}
 let m=Mirror(reflecting:value)
 if m.displayStyle == .optional {return m.children.first.map{project($0.value,depth+1)} ?? NSNull()}
 if m.displayStyle == .collection{return m.children.map{project($0.value,depth+1)}}
 var d=[String:Any]();for c in m.children {d[c.label ?? "unnamed"]=project(c.value,depth+1)};return d
}
var executed=0
for (name,kind,input,wire) in cases where CommandLine.arguments.count == 1 || CommandLine.arguments[1] == name {
 executed += 1
 emit(["event":"case-begin","case":name])
 let selectedDecoder: UnsafeMutableRawPointer = kind == "surface" ? decoder : renderDecoder
 var prepared=input
 if wire {
  let data=try PropertyListSerialization.data(fromPropertyList:input,format:.binary,options:0)
  prepared=try PropertyListSerialization.propertyList(from:data,options:[],format:nil) as! [String:Any]
  emit(["event":"wire-roundtrip","case":name,"bytes":data.count,"magic":String(data:data.prefix(8),encoding:.utf8) ?? ""])
 }
 let lifetimeControl=name.hasPrefix("input-lifetime-")
 weak var observed:NSData?
 if lifetimeControl {
  var backing:NSData?=Data(repeating:0x31,count:256) as NSData
  observed=backing;prepared["extraOwnedData"]=backing;backing=nil
 }
 func make<P>(_ type:P.Type) {
  let create=unsafeBitCast(producer,to:(@convention(thin)(consuming [String:Any])->P).self)
  let native=create(prepared)
  if lifetimeControl {prepared.removeAll();precondition(observed != nil);emit(["event":"input-owner-live","case":name,"weak_live":true])}
  func decode<T>(_ type:T.Type) {
   let f=unsafeBitCast(selectedDecoder,to:(@convention(thin)(consuming P)throws->T).self)
   emit(["event":"decode-begin","case":name])
   do {let value=try f(native);emit(["event":"decoded","case":name,"kind":kind,"fields":project(value)])}
   catch {emit(["event":"threw","case":name,"kind":kind,"error":String(describing:error)])}
  }
  if kind == "surface" { _openExistential(payloadType,do:decode) }
  else { _openExistential(renderType,do:decode) }
 }
 _openExistential(propertyType,do:make)
 if lifetimeControl {precondition(observed==nil);emit(["event":"input-owner-released","case":name,"weak_zero":true])}
}
emit(["event":"completed","cases":executed])
withExtendedLifetime(library) {}
