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
guard let bitmapType=_typeByName("21PreviewsMessagingHost17BitmapDescriptionV") else {fatalError("bitmap type missing")}
precondition(layout(bitmapType).0==80)
precondition(layout(propertyType).0==8 && layout(payloadType).0==144 && layout(renderType).0==104)
emit(["event":"qualified","surface_size":layout(payloadType).0,"render_size":layout(renderType).0])
let makeImage=symbol("$s21PreviewsMessagingHost17BitmapDescriptionV9makeImageSo10CGImageRefayKF","PreviewsMessagingHost",0x78708)
let releaseError=unsafeBitCast(dlsym(UnsafeMutableRawPointer(bitPattern:-2),"swift_errorRelease")!,to:(@convention(c)(UnsafeMutableRawPointer)->Void).self)
let directory=URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
func createImage(_ file:String,_ change:String?)->CGImage? {
 var prepared=try! PropertyListSerialization.propertyList(from:Data(contentsOf:directory.appendingPathComponent(file+".bplist")),options:[],format:nil) as! [String:Any]
 // Explicit current fields; frozen predecessor fixtures omit these.
 prepared["snapshotCornerRadius"]=Double(0)
 prepared["scaleFactor"]=CGFloat(2)
 var completeBitmap=prepared["bitmapDescription"] as! [String:Any]
 completeBitmap["bitsPerComponent"]=Int(8);completeBitmap["bitsPerPixel"]=Int(32);completeBitmap["colorSpace"]="kCGColorSpaceSRGB"
 prepared["bitmapDescription"]=completeBitmap
 if let change=change {
  var bitmap=prepared["bitmapDescription"] as! [String:Any]
  if change=="color" {bitmap["colorSpace"]="org.xclibre.no-such-color-space"}
  if change=="width" {bitmap["width"]=0}
  prepared["bitmapDescription"]=bitmap
 }
 var image:CGImage?
 func make<P>(_ type:P.Type) {
  let create=unsafeBitCast(producer,to:(@convention(thin)(consuming [String:Any])->P).self)
  let native=create(prepared);prepared.removeAll()
  func decode<R>(_ type:R.Type) {
   let f=unsafeBitCast(renderDecoder,to:(@convention(thin)(consuming P)throws->R).self)
   let render=try! f(native)
   let value=Mirror(reflecting:render).children.first{ $0.label=="bitmapDescription" }!.value
   precondition(Swift.type(of:value)==bitmapType)
   func construct<B>(_ type:B.Type) {
    let description=value as! B
    withUnsafePointer(to:description) { pointer in
     var raw:UnsafeMutableRawPointer?
     emit(["event":"native-image-call","fixture":file,"control":change ?? "valid"])
     let error=owned_make_image(makeImage,UnsafeRawPointer(pointer),&raw)
     if let error=error {precondition(raw==nil);releaseError(error);emit(["event":"native-image-threw","control":change ?? "valid","error_reference_released":true]);return}
     precondition(raw != nil)
     image=Unmanaged<CGImage>.fromOpaque(raw!).takeRetainedValue()
     precondition(CFGetTypeID(image!)==CGImage.typeID)
    }
   }
   _openExistential(bitmapType,do:construct)
  }
  _openExistential(renderType,do:decode)
 }
 _openExistential(propertyType,do:make)
 return image
}
var count=0
for flags in ["2002","4002","2001","4001"] {
 guard let image=createImage(flags,nil) else {fatalError("valid image rejected")}
 // Decoder, description, original dictionary and input data scopes have ended.
 let provider=image.dataProvider!.data! as Data
 precondition(image.width==3 && image.height==2 && image.bytesPerRow==16)
 precondition(image.bitsPerComponent==8 && image.bitsPerPixel==32)
 var rgba=[UInt8](repeating:0xcd,count:56)
 rgba.withUnsafeMutableBytes { bytes in
  let context=CGContext(data:bytes.baseAddress,width:3,height:2,bitsPerComponent:8,bytesPerRow:20,space:CGColorSpace(name:CGColorSpace.sRGB)!,bitmapInfo:CGBitmapInfo.byteOrder32Big.rawValue|CGImageAlphaInfo.premultipliedLast.rawValue)!
  context.setBlendMode(.copy);context.interpolationQuality = .none
  context.draw(image,in:CGRect(x:0,y:0,width:3,height:2))
 }
 emit(["event":"image-and-draw","case":flags,"width":image.width,"height":image.height,"bytesPerRow":image.bytesPerRow,"bitmapInfo":image.bitmapInfo.rawValue,"provider_hex":provider.map{String(format:"%02x",$0)}.joined(),"rgba_hex":rgba.map{String(format:"%02x",$0)}.joined(),"input_scopes_ended":true])
 count += 1
}
for mode in ["color","width"] {precondition(createImage("2002",mode)==nil);count += 1}
emit(["event":"completed","cases":count,"scope":"Actual private image construction and public drawing only; no Canvas scene or SwiftUI rendering"])
withExtendedLifetime(library) {}
