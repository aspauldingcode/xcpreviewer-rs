# Read-only source watch

`--read-only` binds the selected Swift file/project for watching while rejecting source saves through this previewer. Source files remain writable in external editors. The option is independent of host/backend/Apple target and defaults off for existing editable workflows.

Session schema adds source_editable. Read-only Session.save rejects before reading save contents, creating a temporary file or replacing the source; an authenticated valid POST/api/source returns403. Environment requests cannot enable editing. External filesystem changes still rebuild, compile failure retains the accepted frame/revision, restoration recovers. Native input/theme/scale/capture and PNG remain separate capabilities.

Browser source becomes a selectable read-only textarea, Save/Auto save are disabled, pending autosave is canceled, and a visible notice directs edits to the external editor. Tab insertion and save shortcuts cannot send source updates in this mode. If reconnecting after local unsaved edits, the local draft is retained with a notice until Reload file is explicitly chosen. Servers lacking the additive field remain editable for compatibility.

Evidence separates four synthetic-renderer/real-file/HTTP policy tests from actual native Catalyst CLI/watch/compile/failure/restoration controls. Native fixture source is disposable; no original-project save request or source mutation was attempted. The new original RootView service57964 is bound read-only, source/manifest hashes unchanged, and browser read-only controls/native rendering are observed. Original-source edit/rebuild cycle is tested on a disposable fixture, not by writing the user's project. No new source-state preservation, full project build, exact iPhone or portable SwiftUI claim.
