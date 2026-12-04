import Foundation
let root=CommandLine.arguments[1]
let expected=root+"/Library/Preferences/org.xclibre.CanvasOracleOwnership.plist"
let domain="org.xclibre.CanvasOracleOwnership"
let defaults=UserDefaults(suiteName:domain)!
defaults.set("owned-preference-control", forKey:"route")
let synchronized=defaults.synchronize()
let result:[String:Any] = ["ns_home":NSHomeDirectory(),"file_manager_home":FileManager.default.homeDirectoryForCurrentUser.path,"synchronized":synchronized,"owned_preferences_file_exists":FileManager.default.fileExists(atPath:expected)]
let data=try! JSONSerialization.data(withJSONObject:result,options:[.sortedKeys]);FileHandle.standardOutput.write(data);FileHandle.standardOutput.write(Data([10]))
