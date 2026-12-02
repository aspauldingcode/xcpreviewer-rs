# Original Swift component in the production Canvas client

This integrates the declared `swift-input-v1` frame ABI into the actual Libre Canvas browser app and the original Swift component worker. WASM retains application hit testing, capture state, value/revision/sequence and pixels; JavaScript transports pointer coordinates and presents pixels. No native host identity or native API fallback exists for this ABI. [Contract](../../../packages/canvas-dev/SWIFT_COMPONENT_CONTRACT.md).

**Scope:** a pinned verified original component bundle through a fresh fixture session, not SwiftUI, arbitrary project/app compilation, a public compiler route or source hot reload. The component has explicit blue/green semantics; appearance controls do not establish adaptive SwiftUI rendering.1x/2x is host pixel scaling, not native Retina. New module/configuration instances reset state.

Actual Mac in-app browser controls covered persistent activation, pause blocking input, resume preserving the instance, imported-module rejection, successful replacement/recovery,1x/2x backing geometry and false initial-pixel-hash rejection. Initial pixel provenance is checked before replacing the accepted canvas. Both failure inputs retained complete exported PNG pixels. These were actual browser pointer actions; the DOM `isTrusted` flag was not separately instrumented in this cohort. [Observed states](browser-controls.json).

Six actual Screenshot PNG downloads were compared across every RGBA channel:96x80 blue and retained blue;48x40 green and retained green;46x30 previous stateless padding renderer;96x80 final green. No screenshot binary or user files are published. [Extents and hashes](png-controls.json). The stateless smoke ran the new app on a fresh read-only copied snapshot/artifact server; delivered59156 was only read, never reset or edited.

The fixture blocks native controller/host calls, rejects native API/asset requests403 and hides native capabilities. Five denied requests were deliberate controls, not browser leaks. Valid-authorized source save rejects403; final delivery defaults mutation controls off and a mutation request rejected403. [Audit and owned cleanup](native-audit.json).

Reproduce with a previously executed original component bundle and its matching `build.json` receipt in the bundle's parent directory:

`python3 tools/re/swift-input-canvas-fixture.py --bundle /absolute/bundle --work /absolute/new-work --port 0`

Use `--controls` only for disposable sessions. A local authorized POST `/fixture/module` with `mode` `import`, `pixels` or `restore` injects the declared failure controls; no user source is rewritten. Normal delivery rejects this route. The fixture verifies exact original source/module hashes and requires a passing build receipt. It does not compile Swift or silently adapt platform APIs.

The clean delivered client is http://127.0.0.1:59160/ (IABTab13, PID72917 at launch; verify identity before actions). Preserve it,59156,59157 and prior native demos. Work is private at `~/.cache/libre-canvas/swift-input-production/delivered`. Last observed value1/revision1/sequence2 at2x/no chrome may change through user interaction. Only exact-owned disposable servers59158/59159 and their tabs were closed; user source/native/phone/Simulator work was untouched.

The browser worker is retained after accepted frames and retired before replacement; input is bound to that exact worker, with bounded replies. Source-state preservation, trusted DOM cancel/lost-capture/blur/timeout controls, keyboard/touch/drag semantics, source compiler/watch integration, general SwiftUI and private/native input parity remain open. Linux/Windows browser execution is unqualified. Code review covered the native-fallback guard, accepted-frame/worker lifetime, serialized input, scale conversion and unchanged stateless behavior; synthetic worker tests from earlier evidence do not fill these open browser cases.
