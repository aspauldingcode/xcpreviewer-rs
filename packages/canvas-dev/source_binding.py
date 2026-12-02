"""Operator-facing identity of bound inputs, independent of preview execution."""
from pathlib import Path


def describe_source_binding(source,project=None):
    # Session already resolves its selected source. Keep that pinned path even
    # when a watched file disappears or its directory contents change.
    metadata=project or {};manifest=metadata.get('manifest')
    return dict(schema_version=1,source_path=str(source),
                project_path=str(Path(manifest).parent) if manifest else None,
                project_name=metadata.get('name'),target=metadata.get('target'),
                watch_scope='project-local-swift-and-manifest' if project else 'source-file')
