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

let anchor=symbol("$s22PreviewsFoundationHost28ConcurrentInvalidationHandleCMa",0x39810)
let baseImage=anchor.advanced(by:-0x39810)
func entry(_ offset:Int)->UnsafeMutableRawPointer {let p=baseImage.advanced(by:offset);precondition(String(cString:owned_symbol_path(p))==path && owned_symbol_offset(p)==UInt(offset));return p}
let addFunction=entry(0x378f8),invalidateFunction=entry(0x361b8)
let cancelFunction=symbol("$s22PreviewsFoundationHost16CancelationTokenV6cancel8callsiteyAA8CallsiteV_tF",0x4f360)
let emptyTraceFunction=symbol("$s22PreviewsFoundationHost17InvalidationTraceV5emptyACvgZ",0x2124)
let tokenMetadata=metadata("22PreviewsFoundationHost16CancelationTokenVyAA23ConcurrentTokenCallbackVG",24,24)
let table=tokenMetadata.load(fromByteOffset:-8,as:UnsafeRawPointer.self)
let destroy=table.load(fromByteOffset:8,as:UnsafeMutableRawPointer.self)
precondition(String(cString:owned_symbol_path(destroy))==path)
precondition(owned_symbol_offset(destroy)==0x4ffb8)
emit(["event":"binding","destroy_offset":owned_symbol_offset(destroy)])
let traceStorage=UnsafeMutableRawPointer.allocate(byteCount:8,alignment:8)
precondition(canvas_call(emptyTraceFunction,nil,nil,nil,traceStorage)==nil)
let traceBits=traceStorage.load(as:UInt.self);precondition(traceBits != 0)
let logLock=NSLock()
nonisolated(unsafe) var callbackNames=[String]()
func callbackSnapshot()->[String] {logLock.lock();defer{logLock.unlock()};return callbackNames}
func closed(_ fd:Int32)->Bool {errno=0;return fcntl(fd,F_GETFD) == -1 && errno==EBADF}
final class Probe {
 let name:String,fd:Int32
 init(_ value:String) {name=value;fd=open("/dev/null",O_RDONLY);precondition(fd>=0);emit(["event":"probe-created","name":name,"fd":fd])}
 deinit {let result=close(fd);emit(["event":"probe-deinit","name":name,"fd":fd,"close_result":result]);precondition(result==0)}
}
@_cdecl("canvas_observer_record")
func record(_ context:UnsafeRawPointer?,_ opaqueTrace:UnsafeRawPointer?) {
 precondition(context != nil && opaqueTrace != nil)
 let probe=Unmanaged<Probe>.fromOpaque(context!).takeUnretainedValue()
 logLock.lock();callbackNames.append(probe.name);logLock.unlock()
 emit(["event":"callback","name":probe.name,"trace_argument_nonnull":true])
}
guard let h=canvas_create(constructor,UnsafeMutableRawPointer(mutating:handleType),failure,callsite) else{fatalError("constructor nil")}
weak var handleObservation=Unmanaged<AnyObject>.fromOpaque(h).takeUnretainedValue()
precondition(handleObservation != nil)
func add(_ p:Probe)->UnsafeMutableRawPointer {
 let t=UnsafeMutableRawPointer.allocate(byteCount:24,alignment:8);t.initializeMemory(as:UInt8.self,repeating:0xcc,count:24)
 canvas_add(addFunction,h,unsafeBitCast(canvas_observer_callback as @convention(c)()->Void,to:UnsafeMutableRawPointer.self),Unmanaged.passUnretained(p).toOpaque(),t)
 emit(["event":"registered","name":p.name,"has_token":t.load(as:UInt.self) != 0]);return t
}
func invalidate(){emit(["event":"invalidate-begin"]);canvas_invalidate(invalidateFunction,h,callsite,traceBits);emit(["event":"invalidate-end"])}
func cancel(_ t:UnsafeMutableRawPointer){emit(["event":"cancel-begin"]);precondition(canvas_call(cancelFunction,callsite,tokenMetadata,t,nil)==nil);emit(["event":"cancel-end"])}
func dropToken(_ t:UnsafeMutableRawPointer){emit(["event":"token-drop-begin"]);if t.load(as:UInt.self) != 0 {precondition(canvas_call(destroy,t,tokenMetadata,nil,nil)==nil)};t.deallocate();emit(["event":"token-drop-end"])}
func releaseHandle(){emit(["event":"handle-release-begin"]);Unmanaged<AnyObject>.fromOpaque(h).release();precondition(handleObservation==nil);emit(["event":"handle-release-end","weak_zero":true])}
if mode=="invalidate" {
 var a:Probe?=Probe("a"),b:Probe?=Probe("b");weak var wa=a,wb=b;let fa=a!.fd,fb=b!.fd
 let ta=add(a!),tb=add(b!);a=nil;b=nil;precondition(wa != nil && wb != nil && !closed(fa) && !closed(fb));emit(["event":"caller-dropped","native_contexts_live":true])
 invalidate();precondition(callbackSnapshot()==["a","b"] && wa==nil && wb==nil && closed(fa) && closed(fb));emit(["event":"contexts-cleaned","fds_closed":true])
 invalidate();precondition(callbackSnapshot()==["a","b"])
 var late:Probe?=Probe("late");weak var wl=late;let fl=late!.fd;let tl=add(late!);precondition(callbackSnapshot()==["a","b","late"] && tl.load(as:UInt.self)==0);late=nil;precondition(wl==nil && closed(fl));dropToken(tl);dropToken(ta);dropToken(tb);releaseHandle()
} else if mode=="cancel" || mode=="drop-token" || mode=="owner-loss" {
 var p:Probe?=Probe("p");weak var observed=p;let fd=p!.fd;let t=add(p!);p=nil;precondition(observed != nil && !closed(fd));emit(["event":"caller-dropped","native_contexts_live":true])
 if mode=="cancel" {cancel(t);precondition(observed==nil && closed(fd) && callbackSnapshot().isEmpty);cancel(t);invalidate();precondition(callbackSnapshot().isEmpty);dropToken(t);releaseHandle()}
 else if mode=="drop-token" {dropToken(t);precondition(observed != nil && !closed(fd));emit(["event":"token-dropped-observer-live"]);invalidate();precondition(callbackSnapshot()==["p"] && observed==nil && closed(fd));releaseHandle()}
 else {releaseHandle();precondition(observed==nil && closed(fd) && callbackSnapshot().isEmpty);cancel(t);precondition(callbackSnapshot().isEmpty);dropToken(t)}
 emit(["event":"contexts-cleaned","fds_closed":true])
} else if mode=="ordering" {
 var a:Probe?=Probe("a"),b:Probe?=Probe("b"),c:Probe?=Probe("c");weak var wa=a,wb=b,wc=c;let fa=a!.fd,fb=b!.fd,fc=c!.fd
 let ta=add(a!),tb=add(b!),tc=add(c!);a=nil;b=nil;c=nil;precondition(wa != nil && wb != nil && wc != nil)
 cancel(tb);precondition(wb==nil && closed(fb) && wa != nil && wc != nil && !closed(fa) && !closed(fc));invalidate();precondition(callbackSnapshot()==["a","c"] && wa==nil && wc==nil && closed(fa) && closed(fc));dropToken(ta);dropToken(tb);dropToken(tc);releaseHandle();emit(["event":"contexts-cleaned","fds_closed":true])
} else {fatalError("Unknown control mode")}
callsite.deallocate();failure.deallocate();traceStorage.deallocate()
emit(["event":"pass","mode":mode,"callbacks":callbackSnapshot()])
