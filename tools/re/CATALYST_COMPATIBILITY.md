# Local UIKit compatibility probe

This original probe compiles and runs UIKit/SwiftUI on the Mac through the public Mac Catalyst SDK. It does not use a phone, Simulator, Xcode bridge or a platform shim. The standalone qualifier is also the basis of the explicitly labelled `--platform catalyst` browser snapshot backend.

```sh
python3 tools/re/catalyst-compatibility-check.py --scheme dark --output /private/tmp/catalyst-result.json
```

The default fixture exercises `NavigationStack`, inline navigation titles and a bottom toolbar. Only original source and sanitized results are published. Raw captures, compiler/runtime logs and owned app bundles stay under `~/.cache/libre-canvas/catalyst-probes/`. The probe briefly creates an owned Mac window, captures its explicitly sized hosting view, and exits. Compiler/runtime limits are45/18 seconds; the owned app also has a12-second deadline. Mach-O must declare Mac Catalyst with deployment27.0; SDK27+ is required.

Measured SDK27.2/arm64 coverage: Light and Dark at2x yield780×1280 PNGs for390×640pt; Light1x yields390×640. Background changes from255 to30 RGB, and inspected native images show the toolbar fully. The initial whole-window capture instead measured391×641pt and clipped a control; explicit hosting-view capture resolves the measured extent/clipping in this fixture without resizing a1x bitmap.

This runtime reports **iPad compatibility idiom**, with41pt top and0pt bottom safe-area insets. Those are not verified iPhone safe areas or widget parity. Exact iPhone/device artwork, input forwarding, state preservation and glass compositor fidelity remain unqualified for this route. The original user's RootView source separately passes a read-only Catalyst typecheck with its Swift5/MainActor settings; its project destination/resources/runtime were not exercised.

Browser integration, source rebuild/failure recovery, independent themes/browser Auto, Retina and PNG controls now have [separate native/browser evidence](../../research/evidence/libre-canvas-catalyst-browser/README.md). `--snapshot` buttons do not forward input. Fresh default Catalyst servers now retain a host and use bounded native AXPress control activation; see the separate [input contract](../../packages/canvas-dev/CATALYST_INPUT_CONTRACT.md). This does not establish raw mouse/touch parity.
