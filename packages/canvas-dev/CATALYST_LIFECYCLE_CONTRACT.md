# Persistent Catalyst replacement contract

Scope: original local UIKit/SwiftUI Tasks fixture, macOS27.2.1 host, arm64-apple-ios27.0-macabi with SDK27.2. This exercises the public persistent Catalyst producer directly through Session; no HTTP/browser/phone/Simulator/private Canvas protocol assertion.

1. Initial Light2x ready frame has native780×1688 pixels and an identity-checked owned app.
2. A real compiler error from an owned source-file modification advances generation but retains the accepted frame/revision and old live host/work. Input while error rejects before native activation.
3. A valid owned source edit produces a new source digest, native bitmap and host identity. After publication, the old LaunchServices helper exits0, the old owned executable is absent from its PID, its work/FIFOs are removed and tracked stdin/stdout/stderr streams are closed.
4. Dark1x configuration produces a new host with native390×844 pixels and matching accepted scheme/scale; the previous host satisfies the same cleanup checks. The unchanged source digest is retained.
5. Session close joins the watcher, retires the final host, removes its work/FIFOs and closes tracked streams. Exclusive native controller acquisition succeeds afterward.

Reproduce with `python3 tools/re/catalyst-lifecycle-check.py --output /tmp/catalyst-lifecycle.json`. The harness creates its own fixture copy and native hosts, uses generation-qualified readiness with65s phase deadlines, bounded subprocesses and8s retirement observations, and closes its session in finally. Do not point mutating tests at delivered demos or user projects.

This does not measure native process exit status directly (the helper exit is observed), every OS descriptor/reference, shutdown escalation usage, forced-startup-hang/kill cleanup, crashes, state preservation, supersession concurrency, automatic animation streaming, browser admission, iPhone semantics or Linux SwiftUI. Native source/config replacement resets application state by design; state reset itself is not asserted by this cohort. One passing cohort is not a stress or long-running guarantee.

Prelaunch acquisition failures have separate real-POSIX/injected-exception [rollback evidence](../../research/evidence/libre-canvas-catalyst-startup-rollback/README.md). The constructor closes acquired raw/managed descriptors, preserves pre-existing log/FIFO paths and removes only its created FIFOs on failure. This is distinct from hung native startup or postlaunch escalation.

A separate [owned command-poll startup-stall cohort](../../research/evidence/libre-canvas-catalyst-startup-stall/README.md) now qualifies the8s response deadline and on-disk-PID/executable-checked owned-app kill escalation before a first receipt. It does not qualify arbitrary deadlock, missing PID files, helper-group fallback or Session pending-host/last-good recovery.
