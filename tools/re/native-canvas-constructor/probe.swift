import Foundation
import Darwin
let path="/Applications/Xcode.app/Contents/SharedFrameworks/PreviewsFoundationHost.framework/Versions/A/PreviewsFoundationHost"
func emit(_ row:[String:Any]) { let data=try! JSONSerialization.data(withJSONObject:row,options:[.sortedKeys]);FileHandle.standardOutput.write(data);FileHandle.standardOutput.write(Data([10])) }
guard let lib=dlopen(path,RTLD_NOW|RTLD_LOCAL) else { fatalError(String(cString:dlerror())) }
let images=(0..<owned_image_count()).filter {owned_image_path($0).map{String(cString:$0)==path} ?? false};precondition(images.count==1)
let bytes=owned_image_uuid(images[0])!;let uuid=(0..<16).map{String(format:"%02x",bytes[$0])}.joined()
let mode=CommandLine.arguments.dropFirst().first ?? "normal"
let expectedUUID=mode=="wrong-uuid" ? String(repeating:"0",count:32) : "a0faa72b8a0938d5a63e574727e3a4fd"
if uuid != expectedUUID {emit(["event":"guard-rejected","reason":"uuid","handle_constructor_calls":0,"loaded_uuid":uuid]);exit(65)}
func symbol(_ name:String,_ offset:UInt)->UnsafeMutableRawPointer {let p=dlsym(lib,name)!;precondition(String(cString:owned_symbol_path(p))==path && owned_symbol_offset(p)==offset);return p}
let constructor=symbol("$s22PreviewsFoundationHost28ConcurrentInvalidationHandleC4name11failureMode8callsiteACSSSg_AA018FulfillmentFailureI0OAA8CallsiteVtcfC",0x3931c)
let callsiteInit=symbol("$s22PreviewsFoundationHost8CallsiteVyACs12StaticStringV_S2uAEtcfC",0x9f114)
let caseInfo=symbol("$s22PreviewsFoundationHost22FulfillmentFailureModeO19softAssertDebugOnlyyA2CmFWC",0x134af0);precondition(caseInfo.load(as:UInt32.self)==2)
func metadata(_ name:String,_ size:UInt,_ stride:UInt)->UnsafeRawPointer {guard let t=_typeByName(name) else{fatalError("native argument type missing")};let m=unsafeBitCast(t,to:UnsafeRawPointer.self),v=m.load(fromByteOffset:-8,as:UnsafeRawPointer.self);let actualSize=v.load(fromByteOffset:64,as:UInt.self),actualStride=v.load(fromByteOffset:72,as:UInt.self);emit(["event":"argument-type","type":name,"size":actualSize,"stride":actualStride]);if actualSize != size || actualStride != stride {emit(["event":"guard-rejected","reason":"argument-layout","handle_constructor_calls":0]);exit(67)};return m}
let handleType=metadata("22PreviewsFoundationHost28ConcurrentInvalidationHandleC",8,8)
let _=metadata("22PreviewsFoundationHost8CallsiteV",mode=="wrong-size" ? 64:57,64)
let _=metadata("22PreviewsFoundationHost22FulfillmentFailureModeO",17,24)
let tag:UInt8=mode=="invalid-mode" ? 3:2
if tag != 2 {emit(["event":"guard-rejected","reason":"mode","handle_constructor_calls":0]);exit(66)}
emit(["event":"argument-qualification","uuid":uuid,"callsite_stride":64,"failure_mode_stride":24,"failure_case":"softAssertDebugOnly","failure_tag":tag])
let callsite=UnsafeMutableRawPointer.allocate(byteCount:64,alignment:8);callsite.initializeMemory(as:UInt8.self,repeating:0xcc,count:64);canvas_callsite(callsiteInit,callsite)
precondition(callsite.load(fromByteOffset:24,as:UInt.self)==1 && callsite.load(fromByteOffset:32,as:UInt.self)==1)
let failure=UnsafeMutableRawPointer.allocate(byteCount:24,alignment:8);failure.initializeMemory(as:UInt8.self,repeating:0,count:24);failure.storeBytes(of:tag,toByteOffset:16,as:UInt8.self)
for index in 0..<10 {
 guard let raw=canvas_create(constructor,UnsafeMutableRawPointer(mutating:handleType),failure,callsite) else {fatalError("native constructor returned nil")}
 var owner:AnyObject?=Unmanaged<AnyObject>.fromOpaque(raw).takeRetainedValue();weak var observed=owner
 precondition(observed != nil && unsafeBitCast(type(of:owner!),to:UnsafeRawPointer.self)==handleType);emit(["event":"native-owner-created","index":index,"weak_present":true])
 owner=nil;precondition(observed==nil);emit(["event":"native-owner-dropped","index":index,"weak_zero":true])
}
callsite.deallocate();failure.deallocate();emit(["event":"pass","handle_constructor_calls":10,"weak_zero_controls":10,"callsite_constructor_calls":1,"callbacks_exercised":false])
