# Current native observer contract

Run `python3 tools/re/native-canvas-observers/run.py --output NEW_PRIVATE_DIRECTORY`.
The current image hash, loaded UUID, symbol path/offset, argument metadata and
token-destroy witness are guarded before use. Only owned SDK 27+/macOS 27 helper
processes are launched under the exclusive controller lock. C/Swift builds have
10s/30s bounds; children 6s inside 8s process-group/root budgets with 2s cleanup.

The current generic observer export calls a concrete registration specialization
at 0x378f8 with handle x20, callback/context x0/x1 and token result x8. The generic
invalidate export calls 0x361b8 with handle x20, Callsite pointer x0 and trace storage
word x1. These selected concrete bodies, generic token cancel 0x4f360 and the actual
destroy witness 0x4ffb8 were inspected in the pinned image before invocation. This
does not reuse the old concrete offsets or call generic entries with missing
metadata/witness arguments. Raw Apple disassembly stays private.

Five native controls must pass: ordered a/b dispatch and synchronous late dispatch
without a live token; cancellation suppressing dispatch and releasing its context;
token destruction preserving a waiting observer until invalidation; handle-owner
loss releasing the context without callback; canceling middle observer b while a/c
dispatch in order. Weak contexts and /dev/null descriptors provide paired live and
released observations. Callback-side strong locals end before return; no blocked/
inflight cancellation contract is inferred. Explicit close return codes and trace
order are asserted independently of helper preconditions.

This verifies the selected shipped framework observer/closure behavior. Opaque
trace arguments are checked nonnull but not decoded. It does not verify numeric
retain counts, unseen resources/inner-state reclamation, user Xcode UI, actual
Canvas rendering/input, portable Apple SwiftUI, concurrency or reentrant cases.
No Xcode MCP, retained private bridge, user project edits or user process actions
are involved. Compiled helpers and raw logs remain in the selected private output.
