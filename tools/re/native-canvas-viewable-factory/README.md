# Current native surface-viewable factory contract

Declared before execution: qualify the current IOSurfacePreviewViewable.create(from:) factory0x8422c, its surfaceID/previewGeometry getters and current PreviewGeometry scalar getters. The factory borrows the PropertyList input: current code copies that value before the consuming payload initializer. Use a borrowing typed adapter, never the old borrowed decoder adapter.

Create one original public IOSurface6x4 resource and obtain only its own ID. Inputs are point sizes3x2 at scale2,6x4 at scale1, an ID0 value control, and a missing-required-ID failure. Expected: native factory preserves the supplied ID; first three yield6x4pixel geometry, requested scale and current default corner radius0. ID0 construction is not an invalid-resource lookup test. Model is used after input PropertyList/creator scopes end. A64byte original NSMutableData under an unused key supplies weak-live before/after borrowing calls and weak-zero after complete call/error scopes.

Release the public resource owner's reference once while a constructed viewable remains alive, then read only its stored numeric ID/geometry. No lookup of released/unrelated IDs, ID reuse, snapshot, pixels or kernel/GPU final reclamation claim. This tests frame VALUE association, not actual resource binding, frame publication or live Canvas.

Wrong loaded UUID rejects before native type/factory calls. Stop on first native positive failure; retain exact source/results, no unchanged crash loops. Exclusive controller lock, all relevant current hashes/UUIDs/offsets and bounded layouts; SDK27+/macOS27, build30s64MiB and owned helper8s process-group deadline. No user Xcode/project/UI/device or Simulator action. Async snapshot ABI/entry is a separate unexecuted frontier.
