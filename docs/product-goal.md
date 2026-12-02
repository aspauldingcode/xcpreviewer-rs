# Product goal: a liberated SwiftUI Canvas

User clarification, 2026-11-01:

> the end goal is making development of any swiftui application for any apple device 1:1 experience on any other system with a liberated, wasm-based xcode preview canvas

This is the product destination. A supported subset is an implementation checkpoint, and every unsupported feature is unfinished coverage toward that destination. A Mac renderer feeding a portable bitmap viewer does not satisfy the execution requirement. Existing native/protocol work remains evidence for reconstruction, with its original limited claims.

## All-host WASM isolation requirement — 2026-12-01

The user explicitly requires the same Xcode-less, macOS-independent product on **macOS, Linux, Windows and future hosts**. macOS is not an exception. Preview application code, SwiftUI-compatible layout/render semantics, view identity, state/lifecycle and input handling must execute in the WASM runtime. Browser clicks must enter that runtime, including hit testing and state changes, rather than activating or controlling a background UIKit/AppKit app. No local or remote Mac process may be needed to keep the product preview working.

The build path must offer an Xcode-less toolchain on every supported host. Apple OS/API27+ compatibility remains a target-semantics requirement, not permission to require locally installed Apple frameworks for the portable runtime. Thin browser/host adapters may provide explicitly granted graphics, input transport, time and resource capabilities. WASM imports are part of the isolation boundary: they must be declared and restricted. A WASM bitmap decoder, native pixel stream, DOM replacement for SwiftUI behavior or native accessibility/mouse forwarding does not meet the runtime requirement. Unsupported functionality must be reported; it must not silently fall back to native execution.

Native producers remain explicitly separate development/reference tools for measured reconstruction and conformance, including on this Mac. Existing delivered native demos are retained as such; their background windows and forwarded input are not a WASM-isolated implementation. This clarification changes acceptance and implementation direction, not the current demos' execution route. No new isolation capability is claimed by this documentation change.

Acceptance requires reproducible app workflows with native producer endpoints unavailable, no background native app, no native input forwarding and no local/remote Mac dependency. Tests must attribute rendering, state transitions, hit testing and lifecycle to the WASM runtime, inspect its import/capability boundary, and exercise successful interaction, rejected/unsupported capabilities and cleanup. A browser-only deployment must function without a native helper. Xcode-less build and runtime tests must cover actual claimed hosts separately; Linux, macOS and future Windows parity cannot be inferred from one host. Current bounded color-layer WASM tests and native demos do not establish this full contract.

## Current delivery priority — 2026-11-14

The user requests a usable no-Simulator Canvas now, with **Apple OS/SDK27+ only**, independently selectable Web UI and Canvas Light/Dark/Auto, browser-preference synchronization for Canvas/titlebar, native Retina pixels, PNG export, real SwiftUI button state and measured device geometry. This is a historical scoped native-reference delivery priority, superseded for product architecture by the all-host WASM isolation requirement above. Native validation may continue as an explicit oracle; product progress must advance the independent runtime. Static function-discovery expansion remains paused. This priority permits product implementation before full native recovery; full recovery remains a parity acceptance requirement, not a reason to block useful tested work.

The current public AppKit host executes SwiftUI and preserves state during tested clicks; rebuilds reset it. iPhone masks/layout proposals are geometry previews using Mac controls. These features do not satisfy the final Mac-free WASM execution, iOS semantics, full device frames, private input protocol or all-host/target contracts. Keep those distinctions visible. Never silently replace native user state with a JavaScript counter.

## Required developer experience

Open real SwiftUI project source on any supported host, including macOS without Xcode, build its preview, select the intended Apple device/environment, interact with it, edit code, inspect errors and see the update with the state/lifecycle behavior of the native Canvas. The reconstructed Canvas UI/control/session application and preview runtime execute through our WASM-based product. Thin host adapters supply platform facilities. Full native Canvas recovery is required for full parity acceptance. Scoped product implementation proceeds alongside evidence-based native validation. The normal build/render/interaction path must work without a Mac service, Xcode, simulator or Apple frameworks running elsewhere. Apple systems remain reference oracles during research and conformance testing.

The target covers iOS, iPadOS, macOS, watchOS, tvOS and visionOS device families, the user-requested iPhone Duo profile label and additional future targets. Exact device identifiers/behavior require verified SDK/native profiles. Versions and configurations must be explicit, so claims are testable against pinned native behavior and new platform releases create visible compatibility work. Host support must be verified on actual non-Apple systems; a WASM target compiled and executed on a Mac alone is insufficient evidence for Linux, Windows or other hosts.

The intended input is application SwiftUI source and its real dependencies/resources. Replacing the app with a hand-authored scene, recognizing a few expressions with a text parser, or displaying a native screenshot can establish component feasibility but cannot establish general SwiftUI execution. Project/module resolution, macros, resources, concurrency and platform integration belong in the coverage contract.

## Meaning of 1:1

Acceptance includes visual output, layout/measurement, text shaping, view identity, state/bindings/observation, transactions/animations, tasks/lifecycle, event routing, focus/navigation, accessibility, environment/traits and code-refresh behavior. Device-specific input and presentation include touch, pointer/keyboard, remote focus, crown and spatial interaction where applicable. Platform-hosted views and system capabilities require explicit implementations or host adapters with measured behavior; silent stubs and hidden native fallbacks do not count as parity.

Deterministic native fixtures require complete matching outputs. Any allowance for native variability must be demonstrated, attributed and scoped; it cannot hide reconstruction errors. Transition sequences and resource/error/cancellation behavior must be compared in addition to initial frames. Developer responsiveness needs measured latency budgets and failure recovery on each claimed host profile.

A compiler success, decompiler result, bitmap match, protocol subset or passing example does not close the full goal. Keep a versioned feature/device/host matrix, application corpus and unresolved-gap register. Existing milestone/issue contracts remain recorded; subset issue completion is never substituted for full product acceptance.

## Present boundary, 2026-11-01

The repository has recovered native payload/protocol/resource behavior, a Rust/WASM bitmap viewer, a bounded primary-layer source path, a Mac SwiftUI source producer and source-watch/browser-follow workflows. The SwiftUI producer still uses native compilation and ImageRenderer on a Mac. The Rust WASM display path does not execute arbitrary SwiftUI applications.

A direct local toolchain check now establishes ordinary Swift 6.3 source compilation with the installed WASIp1 SDK and execution through Node WASI, with an independently expected counter output of 0, 1, 2. A separate SwiftUI state/button fixture fails with no such module SwiftUI. These are Mac-hosted build/execution checks, not a non-Apple host result. This identifies the absent compatible SwiftUI module/runtime as a concrete dependency. See the [portable Swift goal evidence](../research/evidence/portable-swift-goal-2026-11-01/README.md); no new private framework call or native Canvas parity is claimed by that check.

## Execution order

1. Complete [native Canvas reverse engineering](canvas-recovery-contract.md), including its UI, project binding, discovery/variants, build/refresh, session/transport, rendering, interaction/state, resources and target-specific behavior. Required unknowns keep this gate open.
2. Derive and validate [per-project integration](omarchy-project-integration.md). Evaluate the user-authorized omarchy-apple-dev foundation for build/project/device tooling; its existing coverage does not establish our all-target Canvas contract.
3. Implement our standalone Canvas UI/session/runtime in WASM around the recovered contracts. The compiler/toolchain and host adapters must preserve each actual project's selected target semantics and dependencies. Native deployment and WASM preview are distinct associated build products.
4. Qualify the complete persistent compile/render/interact/update workflow against native references, then close feature/device/host coverage without silently excluding unsupported requested targets. A small interactive slice remains an intermediate checkpoint, with the native recovery gate first.

Ordinary Swift-to-WASM feasibility and existing render/protocol components remain useful preparatory evidence. The previous local missing SwiftUI module result is not a claim that no reusable compatibility work exists elsewhere. Upstream simulation/build work must be evaluated at its measured scope and native parity verified independently.

Active priority is the usable no-Simulator local preview and scoped runtime validation described above. Existing milestones and the full end goal remain incomplete. Publication approval and the prohibition on publishing Apple binaries/private dumps remain unchanged.

## Host boundary clarification — 2026-12-01

The user reiterates Linux/omarchy-apple-dev operation without Xcode as the future normal product route. This Mac is still required for the current native Xcode Canvas reconstruction and conformance work; it is an oracle and optional native producer, not a permanent runtime dependency. Keep host OS, Apple application target and preview execution backend separate. Portable execution must not silently dispatch to a Mac/Xcode service. Current bounded WASM color-layer execution is distinct from native SwiftUI snapshots and the unfinished general compatible SwiftUI runtime. Simulated Linux routing tests do not qualify an actual Linux host. No fresh upstream installation/import or expanded upstream compatibility claim accompanies this boundary change.
