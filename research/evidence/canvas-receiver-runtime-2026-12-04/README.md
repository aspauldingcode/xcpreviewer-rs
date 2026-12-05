# Current receiver callback adapter failure — stopped

**This is a failed owned native experiment, not verified message delivery.** No user Xcode app/project, device, Simulator or live preview was operated. Full Apple SwiftUI/WASM remains open.

The current one-way receiver witness at0xd780 forwards to0xd234. Its callback invocation is present in two matching-PID owned crash stacks. The original layout-qualified receiver closure field was initialized with an original static relay and retained original Swift Probe context; this is not the native DaemonConnection constructor. The current UVPropertyList initializer was qualified separately: PreviewsServices loaded UUID72aa1cfd473a3cb8beaa1e3b28096636, initializer offset0x1ef4, encoding@24@0:8@16. Qualification PID23585 exited0, empty stderr. The experiment uses an owned XPC dictionary value containing original binary-plist data, with no endpoint, connection, listener or live transport.

## Failures and changed controls

1. PID24706: SIGBUS(-10), empty stderr, inside our callback's generic value reflection; native receive appears beneath it. Only metadata preflight output completed. No case or cleanup assertions completed.
2. Changed adapter explicitly invokes native LazyPropertyList initializeWithCopy instead of loading the borrowed address as a Swift value. PID25234: SIGSEGV(-11), empty stderr, in swift_retain through a FoundationHost copy path inside that callback. This does **not** confirm an ownership-only explanation or a fixed adapter. Both children/wrappers were waited. Neither was a user Xcode crash; no Apple defect is claimed.
3. Changed route stopped all receive attempts. A metadata-only origin control PID25786 exited0/empty stderr: exact LazyPropertyList accessor metadata equals name lookup; copy witness is current MessagingHost0x90908. Duplicate type lookup is not supported as the cause.
4. A field-contract SPI helper failed compilation because this SDK exposes Swift through its public interface and `_forEachField` is unavailable. It never executed. Diagnostic summary is retained; no full compiler log file was captured.

The borrowed callback argument shape/ABI or adapter handling remains unresolved. Three intended dictionary/malformed/array controls, lazy parse results, byte survival, optional reply, context destruction and carrier cleanup are **not verified**. Native stack entry alone is not successful delivery. No repetition of either failing adapter is permitted as the next step.

Original prototype sources are frozen as non-executable `.txt` files under `prototype/`. Initial and explicit-copy behavior variants, exact acquisitions, source seals and sanitized matching-PID stack projections are retained. Apple crash reports, pointers and disassembly remain private. No unsafe receiver runner is installed in tools.

Next: qualify the exact current relay field type and borrowed parameter representation, or use a no-copy/no-reflection discriminant-only observer after declaring its boundary. Keep normal-preference Xcode launch withheld while the exception remains pending. Do not repeat source codecs, bitmap tests or unrelated renderer work to mask this gap.
