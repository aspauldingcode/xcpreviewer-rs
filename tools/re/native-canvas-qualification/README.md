# Current Canvas framework qualification

Run `python3 tools/re/native-canvas-qualification/run.py --output NEW_PRIVATE_DIRECTORY`
on the pinned Mac/Xcode installation. Generated executables stay in that private
directory; commit only original source and sanitized JSON.

This helper verifies the current image hash before building/executing, acquires
the exclusive controller lock, requires SDK27+, and explicitly targets macOS27.
The owned process checks loaded-image UUID and symbol path/offset before resolving
three known Swift type metadata records. A wrong expected UUID must reject with
exit65 before type metadata queries. Build/helper/root-cleanup budgets are bounded.

The handle's8byte value-witness size is a class reference size, not its heap-instance
size or a verified field layout. The trace value is8bytes and generic token24bytes
on this pinned image. These measurements do not qualify constructor/invalidation/
observer calls, callback ordering, object ownership or resource release. Those are
the next native contracts to requalify before investigating actual Canvas preview
updates, rendering and input transport. No user Xcode process or private bridge is
used, and this does not establish portable Apple SwiftUI execution.
