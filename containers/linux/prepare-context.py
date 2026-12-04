#!/usr/bin/env python3
"""Create a NEW allowlisted source snapshot, never a host SDK/home/.git mount."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DIRECTORIES=['containers/linux','packages/canvas-dev','packages/wasm-input-core','packages/libreui','examples/wasm-counter','examples/wasm-composition','examples/wasm-optional','examples/wasm-opacity','examples/wasm-rounded','examples/wasm-measurement','examples/wasm-hstack','examples/wasm-vstack','examples/wasm-environment','examples/wasm-semantic','examples/portable-layers','examples/portable-padding']
FILES=['tools/re/worker-failure-fixture.py','tools/re/wasm-pointer-map-check.py','tools/re/reloop/__init__.py','tools/re/reloop/primarygrammar.py','tools/re/wasm-composition-check.py','tools/re/swift-component-source-check.py','tools/re/wasm-counter-check.py','component.py','canvas.py','examples/canvas-primary.swift','research/evidence/libre-canvas-portable-padding/native-oracle.json']
SUFFIXES={'.py','.swift','.c','.h','.m','.js','.mjs','.json','.html','.css','.svg','.md','.modulemap','.txt','.sh'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False);paths=set()
 for directory in DIRECTORIES:
  for path in ROOT.joinpath(directory).rglob('*'):
   if path.is_symlink():raise ValueError('Source snapshot rejects symlinks: '+str(path))
   if any(x in ['__pycache__','.git','node_modules','target'] for x in path.parts):continue
   if path.is_file() and (path.suffix in SUFFIXES or path.name in ['Dockerfile','module.modulemap']):paths.add(path.relative_to(ROOT))
 paths.update(Path(x) for x in FILES);manifest={}
 for path in sorted(paths):
  source=ROOT/path
  if source.is_symlink():raise ValueError('Source snapshot rejects symlinks')
  data=source.read_bytes();dest=a.output/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);manifest[str(path)]=hashlib.sha256(data).hexdigest()
 record=dict(schema_version=1,source_commit_at_snapshot=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),working_tree_dirty=bool(subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain'])),files=manifest,host_bind_mounts_required=False,scope='allowlisted source bytes; not reproducible-image or full SwiftUI qualification')
 (a.output/'source-manifest.json').write_text(json.dumps(record,indent=2)+'\n');shutil.copyfile(a.output/'containers/linux/Dockerfile',a.output/'Dockerfile');print(json.dumps(dict(files=len(paths),bytes=sum((a.output/x).stat().st_size for x in paths))))
if __name__=='__main__':main()
