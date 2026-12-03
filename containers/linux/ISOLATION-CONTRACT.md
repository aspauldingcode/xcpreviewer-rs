# Restricted Linux guest: operation-level controls

This supplements Docker inspection with actual operations. It does not establish
universal sandbox security, full SwiftUI portability, or Linux-browser coverage.
These probes exercise a Python process in the outer container, not WASM socket
or filesystem imports. The original zero-import WASM boundary is tested separately.
Only Linux/non-root guests may execute these probes. The Mac host must reject
before any filesystem or socket probe. No Apple deployment target/SDK is used.

The restricted OCI cohort must have uid10001, a read-only image root, no network,
no host mounts, dropped capabilities and bounded writable `/work` tmpfs.

Required operations:

1. A temporary write under image-root `/var/tmp` fails with `EROFS`.
2. A5-byte temporary `/work` write/read succeeds and closes/removes its probe.
3. A5-byte TCP loopback transfer succeeds; all owned sockets close.
4. A bounded connect toward documentation address192.0.2.1:9 fails immediately
   with `ENETUNREACH`. Timeout, connection refusal or successful connection is
   insufficient evidence for this contract and must fail the probe.

A second cohort changes only the root mount to writable. The same strict probe
must create/close its owned temporary file, record `root-write-allowed`, and exit1.
An arbitrary crash, unrelated error or timeout must not count as that control.
Both cohorts retain JSON results, exit status, stderr and inspected Docker config.
The writable counterpart demonstrates that the negative root result depends on
the mount restriction, rather than only directory permissions or a broken probe.

These are specific Linux errno/operation contracts. They do not qualify Windows,
macOS native APIs, external network services, or the failed local Apple Container
cohorts. Existing WASM lifecycle/pixel campaigns remain separate tests.
