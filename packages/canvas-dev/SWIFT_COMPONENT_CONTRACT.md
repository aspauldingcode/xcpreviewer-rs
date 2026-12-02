# Original Swift component ABI in the Canvas client

Opt-in frame ABI `swift-input-v1` is an original48x40 two-color action component, not SwiftUI or an app compiler. Frame kind remains `portable`; module/source SHA256 identify the exact accepted build, `pixel_sha256` identifies its initial tight RGBA frame, and scale1/2 is host pixel scaling, not native Retina. It has no native host identity or native input route. Only explicitly tagged frames may select this ABI; ordinary primary-layer frames keep their existing stateless renderer.

The existing Canvas UI loads the pinned module into the existing original component worker, validates initial pixels before accepting the canvas, and retains that worker for down/up/cancel. Swift/WASM owns hit testing, capture state, value, revision, sequence and pixels. DOM pointer IDs/capture and view coordinate conversion are transport bookkeeping. Input must remain bound to the accepted worker/module. Failed module replacement retains displayed pixels and disables the retired instance; successful replacement/new instance resets state. Pause-follow blocks new pointer input while preserving the accepted instance. Host scaling/chrome are presentation only.

Qualification must run the actual production app/client worker on a fresh owned session, distinguish trusted pointer events from test messages, measure last-good retention, and preserve all delivered previews. General SwiftUI, private input parity, keyboard/touch/drag, native Retina and state-preserving rebuild remain separate open work. A pinned-bundle fixture integrates production client code; it does not establish a public app compilation route. The source-bound route below adds only the declared original component ABI.

## Source-bound original component route

`component.py SOURCE.swift --work-dir NEW_DIRECTORY` watches one explicit regular UTF8 Swift file of1–65536 bytes. It invokes a selected Embedded Swift compiler for `wasm32-unknown-none-wasm`, typed original C pixel storage, fixed-memory linker and bounded Node ABI admission. No source-pattern translation, declaration rewriting, Apple SDK/target, native factory, project/package hooks or native fallback is used. Standalone Swift/LLVM/Node and Python are host build tools; application state/render/input stay in the resulting browser WASM. Current process control is POSIX; Windows host execution remains unqualified.

`build.py` compiles exact provided bytes; `admit.mjs` checks imports/exports, fixed48x40 geometry, memory/allocation bounds, initial frame digest, invalid-render no-write and invalid-kind no-mutation. It does not assert a fixed palette/hit-test model or SwiftUI behavior. The fixed47-packet qualification remains separate. Measured frame bytes, module digest and source digest must agree at acceptance. Source can change colors through actual Swift compilation; unsupported SwiftUI/framework imports remain compiler errors.

Compile failures and ABI failures retain the prior accepted frame/module in the server and the current browser instance. Successful rebuild increments `instance_generation`; this participates in the browser frame key so accepted rebuilds can create a fresh instance even when other metadata is identical. No state-preserving reload is promised. Selected source can be edited externally; browser saves reject403. Replacement symlink/FIFO admission rejects before reading. Source changes during a build are checked before acceptance, but exhaustive filesystem races are not qualified.

Each tool has explicit environment and cancellation support: compiler identity30s, Swift compile30s/64MiB output, C/link10s, Node5s, owned process cleanup2s. SDKROOT/DEVELOPER_DIR are removed from build environments and xcrun is a rejecting sentinel. Watcher stop cancels bounded tools and joins within3s; arbitrary descendants/resource exhaustion are not qualified. Build receipts and at most100 attempt records preserve provenance/failures. A browser build-status source hash may describe newer rejected source; the accepted frame's own source/module hashes remain authoritative.

## Optional appearance ABI

`swift-input-theme-v1` adds exactly `canvas_set_scheme(UInt32)->Int32` and `canvas_scheme()->UInt32` exports. Modes0/1 are Light/Dark; setter0 means accepted, invalid mode returns-1 without mutation. The setter must preserve input value/revision/sequence/capture. Node admission measures initial Light/Dark hashes, checks invalid-mode immutability and Light restoration. A fresh browser instance receives the resolved scheme before initial render and verifies its matching initial pixel hash.

Appearance/presentation updates for this ABI stay on the accepted worker and share the serialized request queue with input. Module/source/ABI/generation/initial pixel hashes define instance ownership; scale, scheme and view-only chrome define presentation. This preserves view state across presentation changes, but successful source builds still replace the instance. Unknown modules/exports/imports reject; legacy `swift-input-v1` keeps its previous presentation/reset behavior. Auto resolves browser prefers-color-scheme independently of Web UI appearance. Exact native typography, native Retina and SwiftUI environment compatibility are not established by the original counter.

## Original Swift view composition opt-in

`--view-library` adds the separately compiled original LibreUI module to both `component.py` and `build.py`. Exact source bytes import it through the real Swift compiler. Supported integer-grid ViewBuilder/ZStack/frame/padding and explicit unsupported APIs are declared in the [composition contract](../../examples/wasm-composition/CONTRACT.md). This does not make Apple SwiftUI imports or arbitrary apps compatible.

The original LibreUI `.opacity` modifier and bounded stored-byte source-over renderer have a separate [opacity contract](../../examples/wasm-opacity/CONTRACT.md). Its integer alpha model is not native SwiftUI color/compositor conformance.

Original `RoundedRectangle(cornerRadius: Int).fill(Color)` uses bounded circular pixel-center binary coverage, with a separate [rounded-shape contract](../../examples/wasm-rounded/CONTRACT.md); this is not native antialias/layout or shape hit-testing parity.

Original measured `Size`/`sizeThatFits` and Color-only backgrounds drive actual WASM bounds under the [measurement contract](../../examples/wasm-measurement/CONTRACT.md). This is bounded integer proposal propagation, not general native SwiftUI layout negotiation.

The original two-expression HStack builder and conservative measured placement have a separate [HStack contract](../../examples/wasm-hstack/CONTRACT.md). Unsupported unstable mixed-flexibility layouts reject; this is not native general HStack distribution parity.

Shared-axis HStack/VStack now qualify one nested fixed/collapsing composition under the [VStack contract](../../examples/wasm-vstack/CONTRACT.md); cross-axis fixed-size reporting is bounded and is not native layout/overflow conformance.

Original typed-selector `@Environment(.colorScheme)` and scoped trait access have a separate [environment contract](../../examples/wasm-environment/CONTRACT.md). Native key-path syntax is not implemented; compiler capability qualification and actual typed-selector runtime evidence are distinguished.
