# Phone-free UIKit browser backend

Actual local Mac Catalyst27/SDK27.2 UIKit capture, original WASM bitmap decoding and Chromium canvas pass. Run only against a disposable copy of `examples/canvas-demos/UIKitCompatibility.swift` with `--platform catalyst --native-factory makePreview --width 390 --height 640`. The reproducible browser control is `packages/canvas-dev/browser-catalyst-check.js`; it edits and restores the demo copy.

Light/Dark with opposite Web UI themes, both Auto controls following browser media changes, native2x780×1280 and1x390×640, PNG button, editor save/native source reload, deliberate compiler failure preserving every last-good canvas pixel, and restored-source exact readback pass. Exported dark PNG is780×1280 and was visually inspected: navigation title, central labels/count and complete bottom toolbar are upright. Raw captures/build apps/compiler logs remain private. Only original code and sanitized scalar/hash assertions are published.

Runtime idiom1 is iPad compatibility; safe areas41pt top/0pt bottom come from UIKit on Mac. This does not establish exact iPhone rendering, iOS device execution, Liquid Glass compositor fidelity, input, animation streaming, private Canvas lifecycle parity or portable SwiftUI execution. Snapshot rebuilding resets state. No phone, Simulator, signing or user-project modification was used. The browser is a WASM bitmap viewer, not UIKit executed in WASM.

The initial unit invocation overlapped browser capture and produced one failure/six errors from exclusive-controller rejection. A serial rerun passes all56 development tests; five new Catalyst tests are synthetic command/receipt guards, distinct from native/browser evidence. No lock was stolen or runtime failure erased.
