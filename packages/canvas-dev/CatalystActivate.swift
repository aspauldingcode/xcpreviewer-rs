// Semantic native control activation in one explicitly owned Catalyst content tree.
// Never posts global events, moves the cursor or visits menu bars.
// Catalyst exposes this AX tree while active; restore the previous application afterward.
import AppKit
import ApplicationServices
import Foundation
import Darwin

var previousApplication:NSRunningApplication?
func fail(_ message:String)->Never{previousApplication?.activate(options:[]);fputs(message+"\n",stderr);exit(2)}
let args=CommandLine.arguments
guard args.count==7,let pid=pid_t(args[1]),pid>0,let x=Double(args[3]),let y=Double(args[4]),let width=Double(args[5]),let height=Double(args[6]),[x,y,width,height].allSatisfy(\.isFinite),width>0,height>0,x>=0,y>=0,x<width,y<height else{fail("Invalid owned activation request")}
guard let owned=NSRunningApplication(processIdentifier:pid),owned.executableURL?.standardizedFileURL.path==URL(fileURLWithPath:args[2]).standardizedFileURL.path else{fail("Owned Catalyst process identity changed")}
guard AXIsProcessTrusted() else{fail("Native control activation requires existing Accessibility access")}
previousApplication=NSWorkspace.shared.frontmostApplication
if previousApplication?.processIdentifier==pid{previousApplication=nil}
defer{previousApplication?.activate(options:[])}
owned.unhide()
let activationRequested=owned.activate(options:[.activateAllWindows])
let activationStart=ProcessInfo.processInfo.systemUptime
let app=AXUIElementCreateApplication(pid);AXUIElementSetMessagingTimeout(app,1)
func attr(_ element:AXUIElement,_ name:String)->CFTypeRef?{var value:CFTypeRef?;guard AXUIElementCopyAttributeValue(element,name as CFString,&value) == .success else{return nil};return value}
func frame(_ element:AXUIElement)->CGRect?{
 guard let p=attr(element,kAXPositionAttribute),CFGetTypeID(p)==AXValueGetTypeID(),let s=attr(element,kAXSizeAttribute),CFGetTypeID(s)==AXValueGetTypeID() else{return nil}
 var point=CGPoint.zero,size=CGSize.zero
 guard AXValueGetValue(p as! AXValue,.cgPoint,&point),AXValueGetValue(s as! AXValue,.cgSize,&size) else{return nil};return CGRect(origin:point,size:size)
}
var windows:[AXUIElement]=[]
let readinessDeadline=activationStart+1.5
repeat {
 windows=attr(app,kAXWindowsAttribute) as? [AXUIElement] ?? []
 if owned.isActive && windows.count==1 {break}
 usleep(25000)
} while ProcessInfo.processInfo.systemUptime<readinessDeadline
guard owned.isActive,windows.count==1,let window=windows.first else{fail("Owned Catalyst scene not active/accessible (activation requested: \(activationRequested), active: \(owned.isActive), windows: \(windows.count)); retry when the scene is available")}
let readyWaitMS=Int((ProcessInfo.processInfo.systemUptime-activationStart)*1000)
guard let bounds=frame(window),bounds.width>0,bounds.height>0 else{fail("Owned AX window bounds unavailable")}
guard let children=attr(window,kAXChildrenAttribute) as? [AXUIElement],let content=children.first(where:{attr($0,kAXRoleAttribute) as? String == kAXGroupRole}) else{fail("Owned AX content group unavailable")}

let point=CGPoint(x:bounds.minX+x*bounds.width/width,y:bounds.minY+y*bounds.height/height)
var candidates:[(AXUIElement,CGRect,String)]=[],visited=0
let roles:Set<String>=[kAXButtonRole,kAXCheckBoxRole,kAXRadioButtonRole,kAXPopUpButtonRole]
func visit(_ element:AXUIElement,_ depth:Int){
 guard depth<24,visited<4096 else{return};visited+=1
 if let role=attr(element,kAXRoleAttribute) as? String,roles.contains(role),let rect=frame(element),rect.contains(point),(attr(element,kAXEnabledAttribute) as? Bool) != false{
  var actions:CFArray?;if AXUIElementCopyActionNames(element,&actions) == .success,(actions as? [String] ?? []).contains(kAXPressAction){candidates.append((element,rect,role))}
 }
 if let children=attr(element,kAXChildrenAttribute) as? [AXUIElement]{for child in children{visit(child,depth+1)}}
}
visit(content,0)
guard let target=candidates.min(by:{$0.1.width*$0.1.height<$1.1.width*$1.1.height}) else{fail("No activatable native control at this point; drag, scroll and text input are not implemented")}
guard AXUIElementPerformAction(target.0,kAXPressAction as CFString) == .success else{fail("Native control rejected accessibility activation")}
// Let SwiftUI commit its state/layout while the owned scene remains active.
usleep(350000)
let value:[String:Any]=["ok":true,"action":"AXPress","role":target.2,"visited":visited,"activation_requested":activationRequested,"native_active":owned.isActive,"ready_wait_ms":readyWaitMS]
print(String(data:try! JSONSerialization.data(withJSONObject:value),encoding:.utf8)!)
