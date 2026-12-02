# Original LibreUI result-builder composition

This slice implements a separately compiled original Swift module named `LibreUI`, genuinely imported by original Swift application source and executed as import-free bare WASM. It does not import Apple SwiftUI, translate source patterns, send a native bitmap, or implement layout/state in JavaScript. Generic `View.body`, `some View`, inherited `@ViewBuilder`, two/three child composition and runtime `if/else` use the real Swift compiler. Source bytes are copied exactly before compilation. The library source hash is part of the build receipt.

Supported APIs are `Color.red/green/blue/clear`, `ZStack`, integer `.frame(width:height:)` and uniform integer `.padding`. This is an integer-grid48×40 model, not native SwiftUI layout parity. ZStack proposes the same extent to children; later opaque pixels cover earlier children. Frame centers a1–48 by1–40 rectangle in the proposal. Padding0–16 insets/clips the proposal, clamping empty dimensions to zero. Opaque/clear samples are supported; general alpha blending, alignment, fractional points, intrinsic sizing, Text/fonts, environment, Button, @State, bindings, lifecycle/tasks, animation, accessibility and platform widgets are unsupported. No Apple assets are used. `import SwiftUI` remains unsupported.

`Composition.swift` provides an original ABI adapter around the composed view. Its existing original hit rectangle/down/up/cancel handler toggles a Swift variable, selecting the ViewBuilder's runtime `if/else`. That adapter is not a SwiftUI Button or @State implementation. Rendering and branch selection run inside WASM. The viewport is not a device preview. Appearance is not adaptive;2x repeats pixels rather than native Retina. Source rebuilds reset state.

Launch a NEW owned source-bound session:

```sh
python3 component.py examples/wasm-composition/Composition.swift --view-library --work-dir /private/tmp/libreui-new-session
```

`--view-library` explicitly compiles only the known original library as a separate module/object, then compiles the unmodified selected source against it. No package hooks or SDK are used. Browser source remains read-only; edit the selected file externally. Existing component admission/last-good behavior applies. No native fallback is available.

`tools/re/wasm-composition-check.py --output /private/tmp/composition.json` compiles the actual module/app and executes WASM with Node. The independent rectangular oracle checks eight whole16384-byte allocations, including row padding/unused tail at strides192/197/256;32invalid-stride no-write controls; actual pointer toggle→alternate branch→cancel→restore; and invalid event no mutation. A real source watcher changes padding4→5, rejects unsupported `.font(1)` in the Swift compiler, rejects padding17 via actual WASM trap during admission, retains the last accepted module/frame, then restores original pixels in generation3. These are compiler/runtime and controller checks, not a browser interaction or native conformance campaign. Windows, real Linux browser, Omarchy and general SwiftUI remain unfinished.
