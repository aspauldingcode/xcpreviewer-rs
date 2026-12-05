# Repository rules

## Close finished native windows and demo servers

After finishing work with a native SwiftUI window or demo server, close it to save resources. Do not leave unused RE clients, AppKit/UIKit/Catalyst hosts, or demo servers running in the background. This applies to demo servers for every backend.

- Preserve required traces, logs, last-good frames, and failure evidence before cleanup.
- Stop the owning demo server and its native hosts through their normal shutdown path. Use bounded waits and verify that the owned processes exited.
- Verify exact process identity and ownership before signaling a process. Never use broad process-name kills or close unrelated user applications.
- An explicitly requested ongoing preview is still in use. Record its purpose and ownership; close it when that work ends. Do not keep clients alive merely because they were used in an earlier test.
- Report cleanup failures and remaining owned processes. Do not claim cleanup succeeded without checking.
