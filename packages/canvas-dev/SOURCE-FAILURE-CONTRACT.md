# Source failure admission and cleanup

This contract covers original Swift WASM components on the measured Mac host
and Linux OCI toolchain. It does not cover native Canvas or browser Worker traps.
Only owned temporary source files are modified; the user's Test project is excluded.

After accepting an original frame and a changed red frame, the actual file watcher
must reject four source controls: invalid Swift, wrong ABI width, a render trap,
and a nonterminating render. Each failure must retain the exact red frame metadata
and its retrievable module bytes. Restoring the original source must publish a
newer generation with the original pixel hash. Failed admission must not become
an accepted generation.

The loop control repeatedly calls the original linked C `canvas_capacity` helper;
it adds no WASM host import. The first empty-loop control did not produce the
expected admission error within the Mac harness's90-second phase wait. Its actual
outcome/cause was not captured. It is retained as a failed control, not evidence
of a Node deadline. The changed control must produce the existing
five-second Node deadline. Trapping must produce the actual Node `unreachable`
error. Per-tool deadlines remain unchanged.

Production failed-attempt records retain the bounded tool's cleanup receipt.
Every tested failure must report a nonzero return code and `root_reaped: true`.
This means the owned subprocess was waited, including the timeout's kill/wait
path. It does not prove absence of unseen descendants or complete OS resource
accounting. The separate watcher-close control retains its three-second join
bound. The simulated compiler unit test checks receipt propagation only; the
source campaign exercises actual compiler/linker/Node operations and real files.

The harness rejects an unexpectedly admitted failure control immediately instead
of waiting out the phase deadline. This makes a changed compiler outcome visible
without repeating an unchanged failure loop. Browser, Linux and native evidence
must remain separately labeled in reports.
