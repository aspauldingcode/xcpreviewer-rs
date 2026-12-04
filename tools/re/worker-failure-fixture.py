#!/usr/bin/env python3
"""Create original WASM event-fault sources in a NEW owned directory; no UI automation."""
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
 original=(ROOT/'packages/wasm-input-core/Input.swift').read_text()
 marker='    guard kind >= 1 && kind <= 3 else { return -1 }';assert original.count(marker)==1
 variants={'original.swift':original,'trap.swift':original.replace(marker,marker+'\n    if kind == 2 { preconditionFailure("owned Worker trap control") }'),'deadline.swift':original.replace(marker,marker+'\n    while kind == 2 { _ = canvas_capacity() }'),'Preview.swift':original}
 a.output.mkdir(parents=True,exist_ok=False)
 hashes={}
 for name,text in variants.items():
  data=text.encode();(a.output/name).write_bytes(data);hashes[name]=hashlib.sha256(data).hexdigest()
 record=dict(scope='Original linked zero-import WASM fault fixtures, not SwiftUI or native Canvas',source_sha256=hashes)
 (a.output/'fixture.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
if __name__=='__main__':main()
