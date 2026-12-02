# xcpreviewer-rs

Follow the [live progress dashboard](https://aspauldingcode.github.io/xcpreviewer-rs/) for overall delivery, milestone tracking, native recovery acceptance and remaining work.

The required product is **WASM-isolated and Xcode-less on every host, including macOS**. Rendering, preview state and input must run in WASM without background UIKit/AppKit apps or local/remote Mac services. Current native demos are development/reference bridges and do not meet this requirement. See the [all-host isolation contract](docs/product-goal.md#all-host-wasm-isolation-requirement--2026-12-01).

The **macOS27+/SDK27+ local Libre Canvas prototype** supports native SwiftUI counter/button input without Simulator, rebuild-and-refresh, separate Web UI/Canvas Light/Dark/Auto controls, true native @2x backing, view-only desktop chrome and PNG export. Installed device profiles provide explicitly scoped geometry previews. [Launch instructions and tested limits](packages/canvas-dev/README.md).

```sh
python3 canvas.py examples/canvas-counter.swift --backend native --native-factory makeMyPreview
```

New platform demos include [Mac Glass Studio](examples/canvas-demos/MacGlass.swift), [iOS Focus](examples/canvas-demos/IOSTasks.swift) and [iOS Settings](examples/canvas-demos/IOSSettings.swift). `--platform ios --ios-device YOUR_DEVICE` uses actual UIKit/SwiftUI snapshots on a paired physical iOS27+ device, with existing authorized signing; browser touch forwarding is pending. All three demos have recorded browser Light/Dark and PNG checks. See the [physical iOS setup and limits](packages/canvas-dev/README.md#physical-ios27-previews-and-demo-gallery).

Native SwiftUI runs in an owned persistent AppKit hosting view; `--snapshot` selects the public ImageRenderer reference producer; the browser decodes its frames in WASM. The separate portable WASM renderer supports primary-color rectangles. General SwiftUI-to-WASM, interactive state-preserving hot reload and full Canvas parity remain open.

The [product goal](docs/product-goal.md) is a 1:1 SwiftUI Canvas development experience for any Apple device on other systems through WASM. Supported subsets and native frame producers are intermediate checkpoints toward full compatibility. Usable native preview development proceeds alongside scoped native runtime validation; [project integration](docs/omarchy-project-integration.md) must preserve each real project’s target, settings, dependencies and resources.

A [supported source-to-frame CLI](docs/reverse-engineering/source-frame-cli.md)
now builds explicit primary-layer expressions into WASM, verifies their complete
frame allocation and publishes a PNG while preserving the last good result on
failure. Try the [sample source](examples/primary-layers.swift).

[Canvas examples](examples/CanvasExamples/README.md) provide an owned Xcode project
for color edits, text and button state, and layout changes. The
[native editing comparison](docs/reverse-engineering/canvas-edit-comparison.md)
records measured behavior and remaining reconstruction gaps.

The proposed roadmap is in [plan.md](plan.md). Its dependency versions, protocol examples, and portability assumptions are proposals to validate against observed behavior.

The current [remaining-work plan](docs/remaining-work.md) orders native capture, protocol/resource recovery, portable feasibility, implementation and acceptance by their actual dependencies.

GitHub delivery tracking: [0 → Reverse-engineered](https://github.com/aspauldingcode/xcpreviewer-rs/milestone/1), then [Reverse-engineered → Fully cross-platform WASM canvas](https://github.com/aspauldingcode/xcpreviewer-rs/milestone/2). Both milestones remain open; issue completion measures their declared acceptance gates.

`master` holds verified milestones; `development` holds ongoing investigation and implementation. Reverse engineering tools and findings land on `development` first, then verified milestones are merged into `master`.

Initial results are in [REVERSE_ENGINEERING.md](REVERSE_ENGINEERING.md), with reproducible [research tools](tools/re/README.md) and a [progress log](PROGRESS.md). The first pass identifies XPC property-list adapters, native JIT loading hooks, and multiple rendering payload types on Xcode 26.6.

The [free agentic RE toolkit](docs/reverse-engineering/toolkit.md) adds a bounded experiment controller, stdio MCP server, GhidraVibe integration, Frida/LLDB tracing, native SwiftUI reference capture and immutable evidence. Its [loop design](docs/reverse-engineering/agentic-loop.md) separates working instrumentation from the remaining live preview protocol campaign.

Exact-output acceptance, evidence anchors, edge-case automation and AI porting strategy: [verification contract](docs/reverse-engineering/verification.md).

Recursive findings: [local XPC coding, malformed-input boundary and static message strings](docs/reverse-engineering/2026-10-08-xpc-boundary.md), followed by [raw coder controls and owned surface lifetime](docs/reverse-engineering/2026-10-08-raw-coder-surface.md).

Latest checkpoints: [owned surface handoff across processes and sender-exit lifetime](docs/reverse-engineering/2026-10-09-surface-ipc.md), then [receiver-first exit, local right counts and retained-port access](docs/reverse-engineering/2026-10-09-surface-receiver.md).

[Continuous RE operation](docs/reverse-engineering/continuous-loop.md) now uses a ten-minute desktop heartbeat in the existing chat, with a [durable work checkpoint](research/loop/continuous.json). Local scheduling requires the computer and desktop app to remain running; the loop advances experiments and implementation, then synchronizes verified progress.

Latest recurring-loop findings: [failed handoff cleanup and surface recycling state](docs/reverse-engineering/2026-10-09-surface-failure.md).

Further recurring-loop findings: [delayed surface reuse and repeatable native ImageRenderer references](docs/reverse-engineering/2026-10-09-reuse-renderer.md).

Portable subset project (LLVM, Node and Pillow; no Xcode): `python3 canvas.py examples/portable-layers --backend portable`. The strict `libre-canvas.json` selects one local source; current renderer supports bounded primary-color layers, not arbitrary SwiftUI. See [portable project contract](packages/canvas-dev/PORTABLE_PROJECT_CONTRACT.md).

Check source admission before building: `python3 canvas.py examples/portable-layers --check-source --backend portable`. This reports the current grammar and unsupported capabilities without a compiler/server; passing admission alone does not verify rendering.

The bounded WASM renderer supports explicit uniform `.padding(P)` after its fixed primary-layer frame. Run `python3 canvas.py examples/portable-padding --backend portable`; this produces transparent border pixels inside WASM and does not launch a native preview app. Limits: [padding contract](packages/canvas-dev/PORTABLE_PADDING_CONTRACT.md).
