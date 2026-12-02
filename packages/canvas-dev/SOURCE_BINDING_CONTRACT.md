# Selected source identity

Session adds source_binding schema1: source_path is the absolute path selected when Session binds; project_path is the selected manifest's parent or null; project_name/target are the selected project metadata or null; watch_scope is source-file or project-local-swift-and-manifest. This identifies watched inputs, not the provenance/version of an accepted frame. Existing frame/source hashes retain that separate role.

No original/copy designation is inferred from path names. The metadata is independent of host OS, Apple target, producer, factory fallback and edit access. A missing file retains its pinned watched path. Full project resources/build semantics are not implied. These local paths are intentional operator-facing data; exclude them from public evidence when they contain private project information.

New browser sessions display the full watched path as selectable text, plus selected project/target and project location when available. All fields use textContent. Missing metadata on older running servers hides the additional line; the existing filename remains. No server restarts, source writes, input or native rebuilds are needed for this identity-only feature. Existing processes acquire the API change only on a future authorized server restart.
