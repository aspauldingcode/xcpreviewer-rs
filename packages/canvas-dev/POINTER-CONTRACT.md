# Original component pointer transport geometry

The host maps an axis-aligned CSS canvas rectangle to intrinsic pixels, then
logical body points. Supported render scales are1/2; view-only chrome adds32points
above the body. This is original transport policy, not private Canvas input parity
or application hit testing. WASM alone decides app activation and state changes.

Primary downs starting in the header or outside the logical body are not sent to
WASM and do not take capture. Once a body down owns capture, finite ups outside
or in the header must still reach WASM to release/disarm. Invalid up coordinates
or geometry become an explicit cancel at(0,0); invalid downs are ignored. Explicit
cancel works even after geometry disappears. Existing pointer-id/worker ownership
and serialization remain responsible for dispatch order and capture lifetime.

All required geometry/client numbers must be finite, rectangle/pixel sizes must
be positive, chrome must be boolean and body height positive. Coordinates remain
fractional; there is no integer snapping or host view/shape hit-test model.

The actual exported product helper is imported headlessly in Node and sends packets
to a real original zero-import WASM instance. The matrix spans scales1/2, seven CSS
zooms (including fractional fit-like0.73), and chrome off/on:28configurations.
Controls cover body activation, outside/header release, invalid-geometry cancel,
rejected downs, explicit cancel and an armed scale/zoom/chrome presentation change.
Full rendered pixels/state are checked after emitted packets. This does not prove
trusted DOM capture, actual browser resize events, rotated CSS transforms, device
masks, keyboard/touch breadth or private input protocol parity.

The browser bundle stays one self-contained `/app.js` so already-running servers
need no new asset route. UI bootstrap runs only with a document; the exported pure
helper runs in Node without a DOM model. Existing delivered tabs are not reloaded.
