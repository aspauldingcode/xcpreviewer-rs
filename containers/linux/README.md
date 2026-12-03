# Libre Canvas Linux qualification guest

**Status:** the OCI recipe and11 runtime campaigns passed on Linux CI
(run46977390644). The local image build and all three Apple Container cohorts
failed; see the retained evidence. Apple Container remains experimental.
Do not treat this as a working local container delivery.

This harness tests the **original bounded LibreUI/WASM subset**, not Apple SwiftUI.
App layout, state, pixel generation and pointer handling execute in zero-import
WASM. The Linux guest supplies Swift/LLVM build tools and a development HTTP
server. Apple Container is a macOS qualification tool, not a product dependency.
No native UIKit/AppKit window participates in this route.

The source context contains allowlisted original source and one sanitized numeric
oracle. It excludes `.git`, SDKs, binaries, image assets, credentials and the user's
Test project. No host directory, socket or SSH agent is mounted. Tests and the
server run as uid10001; initial package installation uses guest root. Network
access remains enabled for package installation. This is a measured dependency
boundary, not a claim that arbitrary guest code has no network access or that
containers prove universal security.

## Reproduce

Use Python3 and an already running Apple Container service. Create new context,
log and container names for every run. The base Swift image index is digest-pinned;
APT package versions are recorded by the actual guest, not lockfile-reproducible.

```sh
python3 containers/linux/bootstrap-guest.py \
  --name libre-canvas-my-linux-check \
  --context /tmp/libre-canvas-my-context \
  --logs /tmp/libre-canvas-my-logs \
  --port 59170 --cpus 1 \
  --kernel /path/to/verified/vmlinux-6.18.56-208-debug
```

Use a per-guest kernel after verifying its download digest. The qualified candidate
is Kata Containers4.3.1 arm64 `vmlinux-6.18.56-208-debug`; the repository evidence
records the release archive and extracted kernel SHA256. No default-kernel or
system-service upgrade is required.

The script does not deliberately delete its guest or logs on failure, and never
stops other containers or the global service. A failed container runtime/manager
may remove guest directories during cleanup; export evidence before teardown. It attempts the declared runtime/check campaigns,
including source edits, compiler failures, traps, last-good retention and watcher
cleanup. Read `check.log` and per-check JSON under guest `/work/check` while available.
Linux CI retains the complete result marker and container configuration as an
artifact; it does not publish the image or generated module.

To serve the guest's own editable Environment.swift copy after passing checks:

```sh
container exec --detach --user 10001:10001 \
  --env LLVM_BIN=/usr/lib/llvm-18/bin libre-canvas-my-linux-check \
  sh -c 'exec python3 /opt/libre-canvas/containers/linux/entrypoint.py serve --port 59170 > /work/server.log 2>&1'
```

Open http://127.0.0.1:59170/. Source is `/work/Environment.swift` inside the guest;
this is not a live mount of host source. The outer guest keeper expires after24h.
Stop/delete only your exact named guest when finished, using the installed CLI's
help. This harness does not promise persistence across container deletion.

The guest HTTP listener explicitly binds wildcard, while Host/Origin/token checks
retain `127.0.0.1:<port>` authority. Publish **the same port** on guest and host,
with **host address127.0.0.1**. The normal non-container server still defaults to
loopback. A wildcard bind alone is not a network security policy.

## Image recipe and known failure

`prepare-context.py NEW_DIRECTORY` also emits a root Dockerfile. The equivalent
OCI recipe is present for other engines, but those engines have not been tested.
On the measured Apple Container0.6.0 host with the existing builder0.7.0,
BuildKit failed before its first install command with `signal: segmentation fault`.
Direct execution and installation in the same Swift base guest succeeded, but
the existing Linux6.12.28 kernel later faulted in its vmap tree during wasm-ld
thread creation, followed by a CPU stall. Its partial results are not a full pass. The
bootstrap route bypasses that builder; it does not claim to fix it. The bootstrap wrapper records its actual execution separately from the image
recipe. A passing single-CPU run does not qualify two-CPU guests or fix the
installed builder/service/kernel combination.

macOS browser against Linux guest is distinct from a Linux browser campaign.
General SwiftUI, native key-path Environment, Text/font rendering, full iOS/macOS
widgets, true native Retina, Windows and Omarchy remain open.

Operation-level controls now pass in Linux OCI run47012188067: actual EROFS and
ENETUNREACH, positive work/loopback roundtrips, and a writable-root strict rejection.
See [the contract](ISOLATION-CONTRACT.md). These probe the outer Python guest;
zero-import WASM behavior is qualified by the separate11-campaign regression.

Linux OCI HTTP lifecycle passes in run47013746758: served WASM executes in
Node, with real source changes, last-good retention, authorization controls and
idle shutdown. See [the contract](HTTP-CONTRACT.md); no Linux browser or host
port-publication claim follows from the guest loopback test.

Current check mode also includes the original semantic-color fixture: run47016487514
passes12campaigns, retaining previous operation/HTTP checks. The original palette
contract is in examples/wasm-semantic; it does not establish native Color/Text or
Linux-browser parity.

Current suite includes actual exported-product pointer geometry/WASM controls:
run47020431357 passes13campaigns. Mac/Linux28configuration/242event-pixel rows
match. Actual browser pointer coverage is a separate Mac cohort, not Linux UI.
