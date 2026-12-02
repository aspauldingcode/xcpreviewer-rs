# Original Swift WASM counter

This source draws a bounded00–99 counter with minus/plus controls and original bitmap digits. Swift inside WASM owns rendering, hit testing, count and Light/Dark colors. It uses no Apple SDK, native window, system font assets or JavaScript application state. It is **not SwiftUI app source support** or native input/typography parity.

Copy `Counter.swift` to a new owned directory, then run `python3 component.py /absolute/owned/Counter.swift --work-dir /absolute/new-work`. External editor saves rebuild the module/reset state; browser source saves are read-only. Appearance changes preserve the accepted instance/count. Web UI and Canvas Light/Dark/Auto are independent.2x means pixel scaling, not native Retina.

Run `python3 tools/re/wasm-counter-check.py --output /tmp/counter.json` for actual compiler/WASM execution with an independent pixel model,414 traced packets,12 fresh-instance hit-boundary cases,14 full allocation comparisons in Light/Dark,56 invalid-render no-write controls, bounds/cancel/rejected-event controls, invalid scheme immutability and independent-instance reset. This CLI/Node proof does not qualify browser or native behavior. [Contract](CONTRACT.md).
