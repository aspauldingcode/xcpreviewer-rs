#!/usr/bin/env python3
"""Retained native trace assertions, not native execution."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parent/"canvas-frame-codec-2026-12-04"))
from verify import verify as verify_basic

def verify(d):
 assert d["returncode"]==0 and d["stderr"]=="" and d["owned_child_waited"] and d["owned_wrapper_waited"]
 rows=d["trace"];assert rows[-1]=={"event":"completed","cases":10}
 assert len([r for r in rows if r["event"]=="case-begin"])==10
 out={r["case"]:r for r in rows if r["event"] in ["decoded","threw"]};assert len(out)==10
 assert sum(r["event"]=="decoded" for r in out.values())==7
 wire=[r for r in rows if r["event"]=="wire-roundtrip"];assert len(wire)==6 and all(r["magic"]=="bplist00" for r in wire)
 bitmap={"data":{"count":8,"data_hex":"0000ffff00ff00ff"},"width":2,"height":1,"bytesPerRow":8,"bitmapInfo":8194,"bitsPerComponent":8,"bitsPerPixel":32,"colorSpace":"kCGColorSpaceSRGB"}
 for name in ["surface-typed-valid","surface-wire-valid","render-typed-valid","render-wire-valid","surface-wire-regions","input-lifetime-success"]:
  r=out[name];assert r["event"]=="decoded";f=r["fields"]
  if r["kind"]=="surface":
   assert (f["surfaceID"],f["width"],f["height"],f["scaleFactor"])==(0,1,0.5,2);f=f["renderPayload"]
  assert f["bitmapDescription"]==bitmap and f["scaleFactor"]==2 and f["snapshotCornerRadius"]==0.125
 region={"path":"owned.root","rect":{"x":0,"y":0,"width":1,"height":0.5},"accessibilityElement":{"count":2,"data_hex":"4142"}}
 f=out["surface-wire-regions"]["fields"];assert f["selectableRegions"]==[region] and f["renderPayload"]["selectableRegions"]==[region]
 assert out["render-wire-missing-data"]["event"]=="threw" and "required key ”data”" in out["render-wire-missing-data"]["error"]
 assert out["surface-wire-missing-data"]["event"]=="decoded" and out["surface-wire-missing-data"]["fields"]["renderPayload"] is None
 for name in ["surface-wire-bad-scale","input-lifetime-error"]:assert out[name]["event"]=="threw" and "invalid value for key ”scaleFactor”" in out[name]["error"]
 for name in ["input-lifetime-success","input-lifetime-error"]:
  events=[r for r in rows if r.get("case")==name];live=next(i for i,r in enumerate(events) if r["event"]=="input-owner-live");done=next(i for i,r in enumerate(events) if r["event"]=="input-owner-released");decode=next(i for i,r in enumerate(events) if r["event"] in ["decoded","threw"])
  assert live<decode<done and events[live]["weak_live"] and events[done]["weak_zero"]
 return {"extended_native_cases":10,"decoded":7,"threw":3,"input_weak_cleanup_controls":2}

if __name__=="__main__":
 print(json.dumps({"extended":verify(json.loads((ROOT/"runtime.json").read_text())),"corrected_basic":verify_basic(json.loads((ROOT/"basic-runtime.json").read_text()))}))
