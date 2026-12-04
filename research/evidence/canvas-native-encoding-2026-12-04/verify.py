#!/usr/bin/env python3
"""Retained native encoding outputs; independent plistlib verifies complete fixtures."""
import json,plistlib,hashlib
from pathlib import Path
ROOT=Path(__file__).parent

def verify(d):
 assert d["returncode"]==0 and d["stderr"]=="" and d["owned_child_waited"] and d["owned_wrapper_waited"]
 rows=d["trace"];assert rows[-1]=={"event":"completed","model_cases":3}
 encoded={r["case"]:r for r in rows if r["event"]=="native-encoded"}
 roundtrips={r["case"]:r for r in rows if r["event"]=="roundtrip"}
 assert set(encoded)==set(roundtrips)=={"render","surface-full","surface-nil"}
 region={"path":"owned.root","rect":{"x":0.0,"y":0.0,"width":1.0,"height":0.5},"serializedAccessibilityElement":b"AB"}
 bitmap={"data":bytes.fromhex("0000ffff00ff00ff"),"width":2,"height":1,"bytesPerRow":8,"bitmapInfo":8194,"bitsPerComponent":8,"bitsPerPixel":32,"colorSpace":"kCGColorSpaceSRGB","byteOrder":"little"}
 render={"bitmapDescription":bitmap,"selectableRegions":[region],"scaleFactor":2.0,"snapshotCornerRadius":0.125}
 surface={"surfaceID":0,"scaleFactor":2.0,"width":1.0,"height":0.5,"selectableRegions":[region]}
 expected={"render":render,"surface-full":dict(surface,renderPayload=render),"surface-nil":surface}
 def projected(v):
  if isinstance(v,bytes):return {"count":len(v),"data_hex":v.hex()}
  if isinstance(v,dict):return {k:projected(x) for k,x in v.items()}
  if isinstance(v,list):return [projected(x) for x in v]
  return v
 for case,tree in expected.items():
  raw=(ROOT/(case+".bplist")).read_bytes();assert raw[:8]==b"bplist00"
  parsed=plistlib.loads(raw);assert parsed==tree
  assert encoded[case]["dictionary"]==projected(parsed) and encoded[case]["input_model_scopes_ended"]
  row=roundtrips[case];assert row["before"]==row["after"] and row["binary_bytes"]==len(raw) and row["magic"]=="bplist00"
  assert isinstance(parsed["scaleFactor"],float)
 assert "renderPayload" not in expected["surface-nil"]
 assert roundtrips["surface-nil"]["after"]["renderPayload"] is None
 errors=[r for r in rows if r["event"]=="encoded-required-field-threw"]
 assert len(errors)==1 and "missing value for required key ”surfaceID”" in errors[0]["error"]
 assert not any(r["event"] in ["binary-serialization-threw","roundtrip-threw","negative-unexpected-success"] for r in rows)
 return {"native_encoded_models":3,"native_roundtrips":3,"required_field_negative_controls":1,"retained_binary_bytes":sum((ROOT/(c+".bplist")).stat().st_size for c in expected)}

if __name__=="__main__":
 for f,h in json.loads((ROOT/"fixtures.json").read_text())["sha256"].items():assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h
 print(json.dumps(verify(json.loads((ROOT/"runtime.json").read_text()))))
