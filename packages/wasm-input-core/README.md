# Embedded Swift WASM input core — component prototype

Run `python3 packages/wasm-input-core/check.py --output /tmp/swift-input-result.json` with an Embedded-Swift-capable swiftc, LLVM clang/wasm-ld and Node. Explicit --swiftc/--clang/--wasm-ld/--node selections are available. No Xcode SDK is requested. This compiles original Swift, links typed C static storage and executes the module with positive/failure controls. Temporary objects/modules/cache are removed; output is a JSON receipt.

The stateful48x40 color-action view, hit testing and admission logic execute in WASM. This is **not a SwiftUI backend**, not an app compiler and not a replacement for the user's project or counter. Browser event transport and integration into Libre Canvas remain unfinished. [Contract](SPEC.md). [Scoped execution evidence](../../research/evidence/libre-canvas-embedded-swift-input/README.md).
