# Linux component server HTTP lifecycle

Target: the original Environment fixture in a non-root Linux OCI guest with no
network, host mounts or Apple SDKs; read-only root and bounded writable tmpfs.
The test creates its own source copy and server on an ephemeral loopback port.
It never touches the actual Test project or existing live previews.

Acceptance:

- CLI startup reports the exact owned PID/source and loopback HTTP authority,
  while the explicit guest listener binds wildcard. This does not test host port
  publication, a Linux browser, or trusted DOM input.
- HTTP serves a hash-identified WASM artifact. Node executes those served bytes
  through the existing17-allocation/10-event environment checker with zero imports.
- Wrong Host/Origin/token, source API writes and all native input/capture routes
  are rejected. Missing artifacts return404. Source/config remain unchanged.
- An authorized presentation update changes frame metadata without replacing the
  module. Invalid scale rejects without changing accepted config. Browser-rendered
  Dark/Light/Auto behavior is a separate qualification.
- A real owned-source padding edit rebuilds with changed pixels; invalid Swift
  preserves the exact last-good frame. Restoring source restores pixels and
  increases instance generation. Authorized refresh triggers another generation.
  These rebuilds reset app state; no source-state preservation claim.
- After the final ready phase, SIGINT stops only the owned CLI. It exits0, is
  reaped within5s, and records
  watcher_alive=false. Forced kill or missing cleanup evidence fails acceptance.

Each HTTP operation is bounded2s, the whole campaign150s, and the guest watchdog
180s. Existing compiler/link/Node budgets remain unchanged. Node execution is not
browser execution or private native Canvas input parity.

Shutdown coverage is after a ready frame. This campaign does not qualify
interrupting an active compiler/build or preserving app state across rebuilds.
