# Native-owned relay buffers and lazy parser controls

The changed C adapter now captures actual current receiver callback values into independently allocated native-owned buffers using the current initializeWithCopy witness. It never loads a borrowed callback value as a Swift generic/Any. The exact relay field/type and native case1/tag1 guards precede each copy.

Owned child **PID38637 exits0/empty stderr** under SDK27.2/macOS27 deployment. Three native one-way calls synchronously capture three LazyPropertyList values through witness0x90908. Native frame temporaries end when receive returns; serialized source creators and UV carriers leave their autorelease scopes. All three carrier weak live/zero controls pass. Each copied value still reports native case1 afterward.

Only then, native lazy getter0x90400 is called on each owned copy. The original dictionary succeeds and its entire semantic tree equals the independently authored expected dictionary, including all four opaque payload bytes410042ff, string array, integer and nested test geometry. Malformed two-byte data and array-root plist each return a native Swift error; two explicit swift_errorRelease calls complete. Error categories/numeric retain counts are not measured. Native witness0x908b8 destroys each copied value; three C allocations are freed and the stored pointer cleared after each. No claim of sole ownership or full framework/CF/GPU resource retirement.

Wrong expected relay type **PID38639 exits65/empty stderr** before receiver/UV/copy setup. This is a helper preflight negative, not an Apple error branch. Both children/wrappers are waited under the exclusive controller lock and8s owned process-group bound; build30s/64MiB. All three Xcode framework hashes plus loaded UUIDs, current field/copy/destroy/getter offsets and actual UV initializer are guarded.

The getter borrows self in x20, returns an owned resilient PropertyList indirectly in x8 and error in x21. A fresh typed output allocation receives it; move/deallocate transfers successful output to Swift outside the callback. An error leaves the output uninitialized, so it is deallocated without destruction. PropertyList metadata accessor0xff234 and output size/stride8/8 are checked. No consuming-initializer adapter is reused for this getter.

Receiver closure-pair setup is original/layout-qualified with nil context, not native DaemonConnection construction. Only original owned XPC dictionary values are created; no connection, endpoint, listener, live IPC, actual frame association, SwiftUI scene rendering/input or portable Apple runtime. Binary-stream equality is untested; full dictionary comparison is semantic. Nested geometry is original test data, not measured UI geometry.

Prior Swift generic callback crashes remain frozen and their root cause unresolved. This passing alternate path does not retroactively fix or validate them. No user Xcode app/project, phone, Simulator, browser delivery or UI state was operated.

The contract was declared before execution in tools/re/native-canvas-relay-buffer/README.md. Reproduce with `python3 tools/re/native-canvas-relay-buffer/run.py --output <new-private-directory>`. Exact original source hashes and complete traces are normative in runtime.json. `verify.py` is a retained-evidence reader, not a native rerun. No new native acquisition was needed to strengthen final trace assertions.

The previously pending supporting Linux subset CI47459976824 completed successfully; it is independent of this private native experiment. Full milestone/target acceptance remains open.

Next: qualify the current two-way reply/context-lifetime boundary or actual frame/identifier consumer association using existing recovery. Do not repeat completed scalar/copy/parser controls unchanged or revive frozen generic callback adapters. Normal-preference Xcode launch exception remains pending.
