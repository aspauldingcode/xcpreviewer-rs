#!/usr/bin/env python3
"""Check retained actual constructor/draw outputs against frozen independent pixels."""
import json,hashlib,plistlib
from pathlib import Path
ROOT=Path(__file__).parent
REPO=ROOT.parents[2]

def verify(d):
 assert d["returncode"]==0 and d["stderr"]=="" and d["owned_child_waited"] and d["owned_wrapper_waited"]
 rows=d["trace"];assert rows[-1]["event"]=="completed" and rows[-1]["cases"]==6
 assert len([r for r in rows if r["event"]=="native-image-call"])==6
 images=[r for r in rows if r["event"]=="image-and-draw"];assert len(images)==4
 pixels=[(0,0,0,0),(1,0,1,1),(63,31,127,127),(128,64,1,128),(7,254,33,254),(255,13,99,255)]
 expected=bytearray([0xcd]*56)
 for i,pixel in enumerate(pixels):expected[(i//3)*20+(i%3)*4:(i//3)*20+(i%3)*4+4]=bytes(pixel)
 fixture=REPO/"tools/re/rust/canvas-core/tests/fixtures/bitmap-image"
 assert bytes(expected)==(fixture/"expected-rgba.bin").read_bytes()
 orders={"2002":(2,1,0,3),"4002":(3,0,1,2),"2001":(3,2,1,0),"4001":(0,1,2,3)}
 assert {r["case"] for r in images}==set(orders)
 for r in images:
  provider=bytearray([0xa7]*40)
  for i,pixel in enumerate(pixels):provider[(i//3)*16+(i%3)*4:(i//3)*16+(i%3)*4+4]=bytes(pixel[c] for c in orders[r["case"]])
  stored=plistlib.loads((fixture/(r["case"]+".bplist")).read_bytes())["bitmapDescription"]["data"]
  assert stored==provider and bytes.fromhex(r["provider_hex"])==provider
  assert bytes.fromhex(r["rgba_hex"])==expected
  assert (r["width"],r["height"],r["bytesPerRow"],r["bitmapInfo"])==(3,2,16,int(r["case"],16)) and r["input_scopes_ended"] is True
 errors=[r for r in rows if r["event"]=="native-image-threw"]
 assert {r["control"] for r in errors}=={"color","width"} and len(errors)==2 and all(r["error_reference_released"] for r in errors)
 return {"native_image_controls":6,"valid_images_and_public_draws":4,"native_throw_controls":2,"provider_bytes_compared":160,"draw_bytes_compared":224}

if __name__=="__main__":
 for name,sha in json.loads((ROOT/"fixtures.json").read_text())["sha256"].items():assert hashlib.sha256((REPO/name).read_bytes()).hexdigest()==sha
 print(json.dumps(verify(json.loads((ROOT/"runtime.json").read_text()))))
