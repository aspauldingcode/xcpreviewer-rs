# Original WASM Worker failure boundary

For an accepted component, an event/render response error or the existing five-second
request deadline retires the owning Worker through the same failure path used by
initial-load failures. Pending requests reject with the actual failure reason,
input ownership is cleared, and the failed presentation key remains blocked.
Polling and further clicks must not silently recreate or reuse that instance.
The last accepted canvas and its PNG export remain available; its state labels
describe that retained frame, including a pressed flag if the down frame was last.
An explicit refresh or a new source/presentation key can start a new instance.

The app, hit testing and fault controls execute in WASM. JavaScript owns transport,
Worker lifetime and presentation only. No native window or DOM app-state model is
involved. A call to Worker.terminate is not independent proof of VM memory release.

Reproduce with `python3 tools/re/worker-failure-fixture.py NEW_DIRECTORY`, then
run `python3 component.py NEW_DIRECTORY/Preview.swift --work-dir NEW_WORK --port 0`.
Use the emitted loopback URL in the permitted browser. Verify a healthy body tap
first. Copy trap.swift over the owned Preview.swift and wait for source hot reload;
the initial load passes real Node admission, but pointer up traps. Click again:
the retained sequence must stay1 and the diagnostic must persist. Repeat with
deadline.swift: pointer up loops through the original linked C capacity helper,
and the five-second browser request deadline must leave sequence1 and a persistent
diagnostic. Verify whole exported PNGs against the independent blue rectangle
control (96x80 at2x, blue x16..<80/y16..<64, transparent elsewhere). Restore
original.swift and verify an actual body tap yields value1/revision1/sequence2.
Close only the owned test tab/controller and retain cleanup evidence.

Qualification is actual Mac in-app-browser input/Worker behavior and PNG readback.
Linux Node/OCI regressions are separate; Linux browser, native Canvas input, full
SwiftUI, source-state migration and independent Worker resource accounting remain
unqualified. Reloading the disposable test tab to load changed app.js is allowed;
existing user deliveries must remain untouched.
