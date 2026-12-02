# Per-guest kernel provenance

The existing6.12.28 guest kernel faulted during qualification. A2CPU6.18.56
candidate also failed; see `research/evidence/libre-canvas-linux-container`.
Do not change the default kernel or repeat these unchanged configurations.

The alternate kernel was extracted from the public Kata Containers4.3.1 release:

- Archive: https://github.com/kata-containers/kata-containers/releases/download/4.3.1/kata-static-4.3.1-arm64.tar.zst
- Archive bytes:676287269
- Archive SHA256: `2c5bf7cde334ad5307d482f45cceda496f91c9b6b96f5278c47f4f4eac1bbae6`
- Exact archive member: `./opt/kata/share/kata-containers/vmlinux-6.18.56-208-debug`
- Kernel bytes:30564864
- Kernel SHA256: `98a1005f8cc395e99b85775b9dce2b239190520b102bf549f4225104dcd7f511`

Verify the archive against the release asset's GitHub API digest before extracting
that single regular-file member; verify the extracted bytes too. Keep archives
and kernels outside the source tree. Extraction used Python zstandard0.25.0 in a
private tool environment; it is not a product runtime dependency. Pass the kernel
using `--kernel PATH` to the bootstrap script. This selects only that new guest.

The source recipe publishes no kernel, OS image or framework binary. OCI engines
and host architectures beyond the recorded cohort require separate execution.
