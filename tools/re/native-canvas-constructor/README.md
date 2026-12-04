# Current native handle constructor contract

Run `python3 tools/re/native-canvas-constructor/run.py --output NEW_PRIVATE_DIRECTORY`.
The runner pins the current Xcode27.2 framework, requires SDK27+, targets macOS27,
holds the exclusive controller lock and builds only original helper code.

The current allocating constructor receives nil name, an empty-payload
softAssertDebugOnly failure mode and a native-constructed Callsite. Current
symbol/UUID/path/offset, enum-case descriptor and value-witness guards precede
construction. Callsite value size/stride is57/64; failure mode is17/24, not24/24.
The constructor's Swift metadata register and indirect arguments were qualified
from the pinned shipped instructions; no historical image offsets are reused.

Ten actual handle constructions must return the expected dynamic class. Each
owned reference must have a nonnil weak observation, followed by weak zeroing
after that reference is dropped. Wrong UUID, unsupported policy and an incorrect
argument-size expectation must reject before either native constructor is called.
Structured traces, stderr and child/wrapper wait receipts are retained. Build
budgets are10s C/30s Swift; children have6s inside an8s process-group budget with
the existing2s cleanup bound. Only owned helpers may be terminated by these tests.

This verifies current native construction and weak-owner lifetime, not callbacks,
observer registration/cancellation, Canvas rendering/input, numeric retain counts,
inner-state release or complete Canvas resource reclamation. The preserved older
runtime harness still rejects this changed image. These controls qualify the next
current-version callback tests; they are not a replacement renderer or portable
Apple SwiftUI implementation.
