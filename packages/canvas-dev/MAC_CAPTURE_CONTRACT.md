# Live Mac frame capture

`Capture current` asks the existing owned AppKit host for a new bitmap. It preserves that host's SwiftUI state and does not rebuild source or dispatch mouse events. `Refresh` rebuilds the view and resets state. This is manual capture, not animation streaming or state-preserving source hot reload.

The authenticated local `POST /api/capture-current` requires the accepted `live_host_id` and `expected_frame_sha256`. It rejects stale frames, non-ready sessions and unsupported hosts before dispatch. Capture retains the existing eight-second native request bound and exclusive controller lock. A changed host, generation or frame during capture discards the result. Invalid event receipts/extents and native errors retain the last accepted frame/revision. Successful capture advances the revision and returns its accepted frame hash; the client uses that hash for subsequent requests. Artifact history stays bounded with the current device mask retained.

Mac builds wait up to nine seconds for the controller, allowing an already active capture to finish. Input and capture retain nonblocking admission. Closing the server cancels a queued build wait without releasing another owner’s lock. A real owned-file/native-build overlap test confirms that the pending build retains its last frame, rejects the superseded capture, admits only the new source frame and closes both owned hosts normally. This is a controlled scheduling test, not proof of every natural timing or controller contention across applications.

Runtime coverage: macOS target27.0/SDK27.2, owned `NSHostingView`, Chromium/WASM display, MacTimer Light at native2x. Two native HTTP captures and two final browser-button captures show advancing timer frames without a host/source/generation change or mouse events. Actual stale-frame HTTP409 retains frame/revision; repeat capture and1200x800 PNG export pass. Seven synthetic/owned-I/O tests cover admission, invalid replies, supersession, failure retention and bounded mask history. These do not verify private Canvas protocols, physical iOS recapture, all scales/profiles, source reload state preservation or streaming.

Run the demo with `python3 canvas.py examples/canvas-demos/MacTimer.swift --native-factory makePreview --port 57955`. Existing servers need restarting to load the new endpoint; the button stays hidden when their snapshot does not advertise `can_capture_current`.

Evidence: `research/evidence/libre-canvas-mac-current-capture`. Browser reproduction: `packages/canvas-dev/browser-capture-current-check.js` through the Playwright CLI.
