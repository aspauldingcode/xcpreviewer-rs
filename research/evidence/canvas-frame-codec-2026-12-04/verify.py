#!/usr/bin/env python3
"""Validate retained native codec traces; this reader does not execute Apple code."""
import json
from pathlib import Path

def verify(d):
    assert d["returncode"] == 0 and d["stderr"] == ""
    rows = d["trace"]
    assert rows[0] == {"event": "qualified", "payload_size": 144, "payload_stride": 144, "property_list_size": 8}
    assert rows[-1] == {"cases": 11, "event": "completed"}
    cases = {r["case"]: r for r in rows[1:-1]}
    assert len(cases) == 11
    fields = {"surfaceID", "scaleFactor", "width", "height", "selectableRegions", "renderPayload"}
    for name, surface_id in [("baseline", 0), ("max-surfaceID", 4294967295), ("null-renderPayload", 0), ("string-renderPayload", 0)]:
        row = cases[name]
        assert row["event"] == "decoded" and set(row["fields"]) == fields
        f = row["fields"]
        assert (f["surfaceID"], f["scaleFactor"], f["width"], f["height"]) == (surface_id, 2, 3.5, 2)
        assert f["renderPayload"]["children"] == 0 and "optional" in f["renderPayload"]["style"]
        assert f["selectableRegions"]["children"] == 0 and "collection" in f["selectableRegions"]["style"]
    for key in ["surfaceID", "scaleFactor", "width", "height", "selectableRegions"]:
        row = cases["missing-" + key]
        assert row["event"] == "threw" and "missing value for required key ”" + key + "”" in row["error"]
    for name, key, mismatch in [("string-surfaceID", "surfaceID", "String, expected UInt32"), ("double-scaleFactor", "scaleFactor", "Double, expected CGFloat")]:
        row = cases[name]
        assert row["event"] == "threw" and "invalid value for key ”" + key + "”" in row["error"] and mismatch in row["error"]
    return {"native_cases": 11, "decoded": 4, "threw": 7}

if __name__ == "__main__":
    print(json.dumps(verify(json.loads(Path(__file__).with_name("runtime.json").read_text()))))
