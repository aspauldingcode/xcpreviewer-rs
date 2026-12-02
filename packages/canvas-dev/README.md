# Libre Canvas local previewer

The browser/server boundary is separate from its producer. **Native producers require macOS27+ and an Apple SDK27+**; older native deployment/SDK floors are rejected. Native bitmap decoding uses Python3/Pillow, Node.js, Cargo and `wasm32-wasip1`. The bounded portable subset uses Python3/Pillow, LLVM (`clang`/`wasm-ld`) and Node.js, with no Apple SDK calls. Actual Ubuntu24.04 CLI/build/watch/Node subset execution is qualified. Linux browser, full SwiftUI and Omarchy integration remain unqualified. See the [backend contract](BACKENDS.md).

```sh
python3 canvas.py examples/canvas-counter.swift --backend native --native-factory makeMyPreview
```

If another project changes your Rust default, qualify `rustup target list --installed --toolchain stable` and install `wasm32-wasip1` for that toolchain if needed. Run with `PATH="$HOME/.cargo/bin:$PATH" RUSTUP_TOOLCHAIN=stable python3 canvas.py examples/canvas-counter.swift --backend native --native-factory makeMyPreview` to scope toolchain selection to Canvas without changing the global default.

Explicit backend selection:

```sh
# Original bounded primary-color WASM execution; no native factory or Apple target.
python3 canvas.py examples/canvas-primary.swift --backend portable
# Existing native commands also accept --backend native explicitly.
```

`--platform` chooses a native Apple producer/target, independently of host OS. Portable mode rejects native factory/device flags rather than silently using a Mac fallback. The session API reports host, execution backend, Apple target and dependency flags separately. `auto` selects only the portable subset; a native factory requires explicit `--backend native`.

Open the printed loopback URL. Native mode defaults to an owned persistent AppKit/SwiftUI host. Browser clicks become native left mouse-down/up events in that process; SwiftUI owns the counter state. Use `--snapshot` to select the public ImageRenderer reference producer instead. No Simulator or Xcode session is launched.

- **UI** and **Canvas** each have independent Light/Dark/Auto controls. Auto reads the browser's live `prefers-color-scheme`. Canvas selection changes native SwiftUI appearance/environment and the painted titlebar together. UI-only changes do not rebuild the canvas.
- @2x is enabled by default. The live host rejects insufficient native backing instead of upscaling1x pixels. CSS zoom/Fit affects presentation; PNG export preserves backing pixels and includes enabled window chrome.
- Desktop titlebar/buttons are view-only decoration; hardware/AppKit material parity is not claimed. Installed iPhone/iPad/Watch profiles supply screen geometry; local mask PDFs are not distributed. Mobile profiles use **Mac SwiftUI**: UIKit widgets, safe areas, status bars and exact device-body artwork are not implemented.
- Source editing/save conflicts, filesystem watching, last-good frames, Swift highlighting, explicit refresh and auto refresh are supported. Rebuilds reset state; tested native state persists across clicks within one host. **Capture current** updates a live Mac frame without rebuilding or resetting its state. Animation/timer streaming, drag/touch/keyboard/IME and full Xcode input parity remain open.

Xcode27 project binding:

```sh
python3 canvas.py /path/to/Test.xcodeproj --backend native --native-factory makeMyPreview
# An explicitly selected zero-argument View constructor also works:
python3 canvas.py /path/to/Test.xcodeproj --backend native --native-factory RootView
```

The new `project.xcproj` JSON format is supported, including target membership, Swift language/default isolation settings, source additions/removals and selected settings refresh. Choose ambiguous targets with `--target`. Legacy `project.pbxproj`, assets, packages, scripts, entitlements and complete destination semantics remain pending. An iOS-only source API does not become available on the Mac just by selecting an iPhone frame.

`@main` and balanced plain `#Preview` registrations are removed only from owned compilation copies. The original source is preserved. A file can follow one unambiguous plain `#Preview { factory() }` when the former factory name disappears. Project binding refuses to silently move the editor to another file. The parser is a bounded lexical adapter, not a general Swift parser.

Portable import-free WASM primary-color subset:

```sh
python3 canvas.py examples/canvas-primary.swift
```

Requires Python3 with Pillow (the historical validation modules import it), LLVM `clang`/`wasm-ld` and Node.js. Override with `--clang`, `--wasm-ld`, `--node`, or `LLVM_BIN`. The complete browser allocation is verified against the build oracle. Solid rectangle2x output repeats uniform pixels; this does not implement native text or general SwiftUI in WASM.

## Checks and evidence

```sh
python3 packages/canvas-dev/test_server.py
python3 packages/canvas-dev/test_project.py
python3 packages/canvas-dev/test_device_profiles.py
python3 packages/canvas-dev/test_live_host.py
python3 -m unittest discover -s tools/re/tests -p test_swiftui_watch.py
node --check packages/canvas-dev/app.js
```

Synthetic builders/catalogs and owned child-I/O controls are labeled separately from native rendering. `native-file-check.py --project --output /private/tmp/project-refresh.json` performs bounded native filesystem changes only in disposable copies. `browser-theme-check.js` exercises independent themes with an adaptive native fixture on port57949; `browser-counter-check.js` exercises the sample counter and selected iPhone mask on port57948. They are Playwright CLI `run-code --filename` functions. The reconnect check uses intercepted API faults and navigates away before removing interception. Reload checks edit files: run only on disposable samples.

[Final OS/SDK27 evidence](../../research/evidence/libre-canvas-27-2026-11-14/README.md) distinguishes measured behavior, failures and open contracts. Native operations use the exclusive controller lock and bounded owned-process deadlines; only owned helpers are closed. Native input is authenticated, coordinate-bounded and tied to the accepted host identity. No full Canvas or all-target milestone is closed by these checks.

## Physical iOS27+ previews and demo gallery

The iOS producer compiles against the **iPhoneOS27+ SDK** and runs an owned app on an explicitly selected **physical iOS27+ device**. It uses UIKit window capture, so iOS navigation, controls and safe-area layout are rendered by iOS. It does not substitute Mac widgets, boot a Simulator, or supply virtual devices. The device must be paired, developer-enabled, available and usable for app launch. Running a preview installs/foregrounds the owned Libre Canvas app. Only an existing unexpired development profile/certificate authorizing that device and bundle is used; no account or provisioning profile is changed.

```sh
# Desktop Liquid Glass music workspace (Play/Pause and Save state).
PATH="$HOME/.cargo/bin:$PATH" RUSTUP_TOOLCHAIN=stable python3 canvas.py \
  examples/canvas-demos/MacGlass.swift --backend native --native-factory makePreview --port 57950

# iOS navigation/list/segmented-control demo on YOUR paired device.
PATH="$HOME/.cargo/bin:$PATH" RUSTUP_TOOLCHAIN=stable python3 canvas.py \
  examples/canvas-demos/IOSTasks.swift --backend native --native-factory makePreview \
  --platform ios --ios-device YOUR_DEVICE_IDENTIFIER --port 57951

# iOS form, toggles and slider demo.
PATH="$HOME/.cargo/bin:$PATH" RUSTUP_TOOLCHAIN=stable python3 canvas.py \
  examples/canvas-demos/IOSSettings.swift --backend native --native-factory makePreview \
  --platform ios --ios-device YOUR_DEVICE_IDENTIFIER --port 57952
```

List paired devices with `xcrun devicectl list devices`. Each demo's **Canvas** Light/Dark/Auto control drives the native environment; each **UI** appearance control remains independent. Auto resolves the browser preference. Appearance/source changes rebuild and relaunch the owned iOS app, then replace the accepted snapshot; previous pixels remain while building or on failure. This is a rebuild-based device snapshot backend, not live injection or streaming. Browser touch forwarding and state preservation across rebuilds are not implemented; interact with controls on the physical device. Snapshots are the app window: system status overlays, hardware bezel and camera artwork are not included. Physical screen geometry is used; a different iPhone cannot be emulated by choosing another mask. The requested 1x/2x raster density is applied by the native UIKit renderer.

iOS signing/build/installation errors are reported in the canvas. Rebuilds terminate only the owned preview app, never Xcode, a Simulator or another app. Capture filenames are unique per build to reject stale frames; old owned frame PNGs are cleaned in that app's Documents directory. Signing material and raw device identities stay in local temporary build directories, not published evidence. The desktop demo uses public SwiftUI glass APIs; exact glass compositor/refraction fidelity in bitmap capture is not qualified.

Native Mac helpers live with their owning server and exit when its stdin pipe closes; there is no fixed idle-session expiry. Requests retain an8-second deadline, and owned shutdown retains bounded escalation. If a helper exits, the server reports an error while retaining its last frame; **Refresh** builds a replacement (state resets). A ready API response now checks the owned host process, but still does not itself prove successful browser decoding. The controlled exit/recovery probe is `python3 tools/re/native-host-exit-check.py --port PORT --parent-pid OWNED_CANVAS_SERVER_PID --output /private/tmp/host-exit-result.json`. It terminates only a guarded owned live-host child; use a disposable demo session. This is distinct from private Canvas lifecycle/resource verification.

## Phone-free UIKit compatibility previews

Real-phone operations are paused at the user's request. For local UIKit navigation/title/toolbar source without a phone or Simulator:

```sh
PATH="$HOME/.cargo/bin:$PATH" RUSTUP_TOOLCHAIN=stable python3 canvas.py \
  examples/canvas-demos/UIKitCompatibility.swift --backend native --native-factory makePreview \
  --platform catalyst --width 390 --height 640 --port 57956
```

This executes native UIKit/SwiftUI through Mac Catalyst27+ on the Mac and sends captured pixels to the WASM browser viewer. The UI explicitly labels iPad compatibility and Mac safe areas. Profiles supply viewport geometry/masks; they do not change UIKit into an iPhone runtime. Canvas Light/Dark/Auto follows the browser independently of Web UI appearance. Native1x/2x, source rebuilds, last-good failure recovery and canvas PNG export are tested. Titlebar is disabled for Catalyst. Default fresh servers now retain the native host and activate native buttons through Accessibility; the owned window briefly activates and then requests previous focus. `--snapshot` disables interaction. Rebuilding resets state. Exact iPhone safe areas, interaction and compositor parity remain open. [Contract and evidence](../../research/evidence/libre-canvas-catalyst-browser/README.md).

The same local Catalyst command also accepts `examples/canvas-demos/IOSTasks.swift` (task list/progress/segmented schedule) or `examples/canvas-demos/IOSSettings.swift` (form/toggles/slider). Use `--width 390 --height 844` and distinct local ports/work directories. Both have actual Light/Dark2x browser/PNG [gallery evidence](../../research/evidence/libre-canvas-catalyst-gallery/README.md); input and exact iPhone semantics remain unqualified.

Catalyst task/Reset/schedule input has [declared scope](CATALYST_INPUT_CONTRACT.md) and [native/browser evidence](../../research/evidence/libre-canvas-catalyst-input/README.md). Drag, scroll, keyboard and slider input remain unavailable. Existing Accessibility trust is required; no permission prompt or protection change is performed.

Settings Notifications/Offline switches have [native Light/Dark and browser Dark/Fit evidence](../../research/evidence/libre-canvas-catalyst-settings-input/README.md). The qualified fresh Settings service is port57960; older57958 remains a snapshot service. Slider/drag input stays unsupported. Native switches can require capture-only settling for exact pixel restoration; no continuous animation stream is claimed.

Persistent Catalyst source/config replacement and real compiler-failure last-good retention have [direct native lifecycle coverage](CATALYST_LIFECYCLE_CONTRACT.md) on an owned Tasks copy. Tracked host streams, work/FIFOs, watcher and controller cleanup are asserted; forced-startup failure, exhaustive resources and long-running stress remain open.

Watch the original project while editing only in your external editor:

```sh
python3 canvas.py /path/to/Test.xcodeproj --backend native --native-factory RootView --platform catalyst --read-only
```

Source is visibly read-only in the browser and valid source-save requests return403; external edits still trigger native rebuilds and last-good failure recovery. Existing commands remain editable by default. [Contract](SOURCE_ACCESS_CONTRACT.md). New local original-project preview: port57964. The separate editable owned-copy preview57962 remains available.

New server sessions expose the exact watched source and selected project/target in a selectable identity line and filename tooltip. Same-named files remain distinguishable; no original/copy inference. Older running servers omit the additive metadata, so the extra line stays hidden until a future server restart. [Contract](SOURCE_BINDING_CONTRACT.md).

Check the portable LLVM/Node toolchain without selecting a source or starting a preview:

```sh
python3 canvas.py --check-toolchain --backend portable
```

The JSON report records invocation/resolved identities and compiles/executes an original bounded wasm32 probe. Missing tools, ABI mismatch and timeouts fail explicitly. This checks a small portable toolchain path, not SwiftUI compatibility or native Apple producers. [Contract](PORTABLE_TOOLCHAIN_CONTRACT.md).
