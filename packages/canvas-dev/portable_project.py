"""Strict one-source portable project provider; no Apple project or build hooks."""
import json
from pathlib import Path

MANIFEST='libre-canvas.json'


def _unique_object(pairs):
    value={}
    for key,item in pairs:
        if key in value:raise ValueError('Duplicate portable project key: '+key)
        value[key]=item
    return value


def resolve_portable_project(manifest,factory,target):
    if factory is not None:raise ValueError('Portable projects cannot select a native factory')
    if target not in [None,'portable-subset']:raise ValueError('Portable project target is portable-subset')
    if not manifest.is_file():raise ValueError('Portable project manifest must be a regular file')
    with manifest.open('rb') as stream:data=stream.read(65537)
    if len(data)>65536:raise ValueError('Portable project manifest exceeds 64 KiB')
    value=json.loads(data.decode('utf-8'),object_pairs_hook=_unique_object)
    if not isinstance(value,dict) or set(value)!={'schema_version','name','backend','source'}:raise ValueError('Portable project requires only schema_version, name, backend and source')
    if type(value['schema_version']) is not int or value['schema_version']!=1:raise ValueError('Unsupported portable project schema')
    if not isinstance(value['name'],str) or (not value['name'].strip() or len(value['name'])>120):raise ValueError('Portable project name must contain 1–120 characters')
    if value['backend']!='portable-subset':raise ValueError('Portable project backend must be portable-subset')
    relative=value['source']
    if not isinstance(relative,str) or not relative:raise ValueError('Portable source must be a relative Swift file')
    path=Path(relative)
    if path.is_absolute() or '..' in path.parts or path.suffix!='.swift':raise ValueError('Portable source must be a local relative Swift file')
    root=manifest.parent;source=(root/path).resolve()
    if not source.is_relative_to(root) or not source.is_file():raise ValueError('Portable source must be an existing file inside its project')
    with source.open('rb') as stream:data=stream.read(1024*1024+1)
    if len(data)>1024*1024:raise ValueError('Portable project source exceeds 1 MiB')
    data.decode('utf-8')
    return source,[],dict(name=value['name'],target='portable-subset',format=MANIFEST,manifest=str(manifest),
        scope='One explicit local source for the bounded portable subset. No SwiftUI, resources, packages or Apple target translation.')
