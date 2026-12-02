# Portable toolchain preflight

canvas.py --check-toolchain selects only the current portable subset. Source is optional in this mode; no Session, source discovery, persistent work directory, native producer or Apple SDK command is started. Explicit native backend/factory/Apple target/device arguments reject. Normal preview commands still require a source.

The check records actual host, invocation and resolved tool identities/versions, preserving invocation names (wasm-ld must not become generic lld). Python Pillow availability is checked for the existing renderer dependency. It compiles an original import-free wasm32 arithmetic/memory probe with the selected LLVM pair, then Node instantiates it and verifies exact result22/imports0/memory131072. This is a toolchain ABI probe, not a Swift compiler/SwiftUI/runtime or browser conformance test.

Version commands have10s deadlines (first LLVM identity on Ubuntu CI was measured at3.107s), compile10s, Node5s. Each command has64KiB stdout/stderr budgets using owned temporary files and child-only file limits. Timeout/interrupt signals only the owned start-new-session process group while its root is still live and waits up to2s for the root. Temporary probe files are removed. This does not qualify detached descendants or arbitrary tool authenticity.

JSON schema1 reports ok, stage, host, scope, tool identities, dependency and execution result. Normal check failure exits1 with bounded diagnostics; interrupts are preserved after cleanup (POSIX SIGINT exit observed); unsupported selection/normal missing source remains CLI error2. --clang/--wasm-ld/--node and LLVM_BIN/PATH discovery continue to apply. Reports can contain private local tool paths; sanitize them before publication.
