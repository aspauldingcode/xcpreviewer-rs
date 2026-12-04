import Foundation
import Darwin
func emit(_ row: [String: Any]) {
    let data = try! JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
    FileHandle.standardOutput.write(data)
    FileHandle.standardOutput.write(Data([10]))
}
let root = "/Applications/Xcode.app/Contents/PlugIns/"
let names = ["PreviewsXcode", "PreviewsIDEAPI"]
let expected = ["84a49c7605703f08b98c9663629d162e", "e1d041e3e94f3680ab76c9022a57869e"]
let path = root + "PreviewsXcode.framework/Versions/A/PreviewsXcode"
guard let handle = dlopen(path, RTLD_NOW | RTLD_LOCAL) else {
    emit(["event": "load-rejected", "error": String(cString: dlerror())])
    exit(70)
}
for (name, uuid) in zip(names, expected) {
    let file = root + name + ".framework/Versions/A/" + name
    let matches = (0..<owned_image_count()).filter { owned_image_path($0).map { String(cString: $0) == file } ?? false }
    precondition(matches.count == 1)
    let bytes = owned_image_uuid(matches[0])!
    let actual = (0..<16).map { String(format: "%02x", bytes[$0]) }.joined()
    precondition(actual == uuid)
    emit(["event": "loaded-image", "image": name, "uuid": actual])
}
let symbol = dlsym(handle, "$sSo17IDEBuildOperationC14PreviewsIDEAPIE02isC5BuildSbvg")!
precondition(String(cString: owned_symbol_path(symbol)) == root + "PreviewsIDEAPI.framework/Versions/A/PreviewsIDEAPI")
precondition(owned_symbol_offset(symbol) == 0x4f0c)
emit(["event": "symbol-bound", "name": "IDEBuildOperation.isPreviewsBuild", "offset": "0x4f0c", "invoked": false])
emit(["event": "pass", "scope": "owned loader and selected binding only; no Canvas callback or rendering"])
withExtendedLifetime(handle) {}
