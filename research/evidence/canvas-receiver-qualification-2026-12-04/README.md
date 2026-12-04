# Current native receiver qualification

Xcode27.2 current shipped PreviewsMessagingHost and PreviewsPlatforms metadata/conformance acquisition passes in an owned SDK27.2/macOS27 helper under the exclusive controller lock. The specialized DaemonConnection<DaemonClientRole>.Receiver reports size/stride16/16, alignment8, relay offset0; its receive witness entries are0xd780/0xd790. Historical entries0x7519c/0x751ac must not be reused.

The positive child PID71074 exits0. Wrong loaded-UUID control PID71076 exits65 before receiver metadata acquisition. Both have empty stderr and are waited by bounded wrappers. The negative control tests our preflight, not Apple's malformed-message handling.

This is **native metadata qualification only**. No receiver storage was initialized, no receive method invoked, no callback delivered and no XPC endpoint created. It does not establish current receive ownership/ABI, frame association, live Canvas, SwiftUI rendering/input or portable Apple SwiftUI. No Xcode launch or user project action occurred.

Original reproducible source: `tools/re/native-canvas-receiver-qualification/{metadata.swift,run.py}`. Run with `python3 tools/re/native-canvas-receiver-qualification/run.py --output <new-private-directory>`. Compiled Apple-linked helpers and disassembly are not published.

Next: inspect only the two selected current receive methods to qualify borrowed/consumed parameters and callback storage, then exercise an owned message with relay ordering and lifetime controls. Keep the actual Xcode host launch withheld while its preference-isolation exception is pending.

The final runner keeps the wrapper alive until its child exits so the outer seven-second process-group deadline owns cleanup. Earlier exploratory qualification also passed (PIDs70598/70601); it is not counted as extra coverage.
