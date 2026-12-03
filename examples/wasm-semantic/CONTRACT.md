# Original scheme-resolved Color.primary

This adds an original bounded palette: primary resolves to opaque black in Light
and opaque white in Dark. Fixed black/white colors do not adapt. This is not a
native semantic-color palette, accessibility contrast variant, Text/font/style
implementation or general SwiftUI compatibility claim. No native oracle is used.

A Color value retains its semantic identity when constructed or stored before a
subtree override. Pixel sampling resolves the active WASM-instance colorScheme;
normal-return scope restoration and serialized execution are as in Environment.
Rounded fill, Color background and opacity composition must resolve at sampling,
not freeze the trait when the Color was created. Existing fixed RGB behavior must
remain unchanged. No host import, JS app-state logic or source rewriting is added.

The independent oracle checks a gray128 base `[4,44)×[4,36)`. With the left view
present, its half-opacity primary block is `[10,22)×[12,28)` (gray64 Light/192 Dark).
The right12×16 rounded block is `[26,38)×[12,28)`, radius4, forced Dark inside Light;
its body is always white and its background corners resolve root primary. Without
the optional left child, the right block recenters to `[18,30)×[12,28)`.
Fixed black/white4×4 blocks at `[20,24)`/`[24,28)×[18,22)` stay fixed in either trait.

The checker requires17 whole pixel allocations/68 invalid-render no-write controls,
10 actual WASM event rows, nonzero/armed state preservation under trait changes,
invalid-mode rejection and exact Light restoration. Source-watch controls require
real padding edit, missing-member and unsupported-style compiler rejection,
padding17 trap/last-good retention, restore and watcher join. Linux/browser/Mac
coverage is only established by the corresponding executed evidence records.
Source rebuilds reset state; native Color/Text, concurrency and trap unwinding
remain unqualified.
