# Physical iOS recapture draft — not runtime-verified

This draft stays on development until an awake-device test passes. Existing snapshot servers use the stable IOSHost template; the new IOSRecaptureHost template is separate. Native touch forwarding and source-state-preserving reload are not implemented.

The draft uses an app-owned Documents/LibreCanvasCapture namespace, unique request/build/process identities, foreground/key-window and native draw guards, standard-range PNG encoding, sRGB conversion that supports RGB and grayscale ICC profiles, and guarded last-frame admission. It activates the owned app and transfers a request; it does not request compilation, installation or termination during recapture. That intended same-process path still needs successful physical execution.

Unit/owned-I/O checks, Swift SDK27.2 compilation, a private native gray-ICC decode, and mocked Chromium UI checks pass. They do not establish native recapture or state preservation. Actual attempts exposed timeout, copy destination, pending-reply and PNG/producer failures. The latest producer compiled and installed, but launch was denied because the phone locked again. Exact producer error receipts have not yet been exercised.

Next test, while the paired phone stays unlocked and the owned preview app is foreground:

1. Start a fresh57954 server for examples/canvas-demos/IOSTimer.swift with --platform ios, --native-factory makePreview and the explicit physical --ios-device. Keep SDK/deployment27+ and existing signing only.
2. Verify a nonblank bootstrap frame and can_recapture, then issue Capture current twice. Require matching runtime identity, unchanged source/generation, advancing revision and changing native timer pixels. Do not use a rebuild as a substitute.
3. Exercise stale-frame, restarted-process, inactive/capture-error and timeout controls with last-good retention; distinguish mocked controls from native controls.
4. Test the actual browser action and PNG, then review before merging to master. If the phone locks, stop repeated launch attempts and wait for an awake-device condition.

The installed input tool's default runner target is15.6. An isolated target27 build produced a27-minimum app but a generated17-minimum Apple XCTest host. That host was not launched or patched. Do not use it under the27-only constraint.

Transport polling controls: 36 unit/owned-I/O checks now pass, including synthetic expected-node deadline exhaustion, unrelated-node rejection and permission failure without retries. These controls do not exercise the physical producer. Native recapture remains unverified.

User paused real-phone use. Local iOS watchers57951–57953 and experimental57954 are stopped. Do not query, install, launch or capture on the phone until explicitly resumed. The pending unlock request is cancelled. A bounded startup journal/filtering reader passes SDK27 typecheck and local tests but has no phone runtime evidence. Continue on local Mac/SDK/portable routes.
