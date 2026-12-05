#!/usr/bin/env python3
"""Retained factory trace/source seal reader; no native execution."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
report = json.loads((HERE / 'runtime.json').read_text())
assert report['state'] == 'passed' and report['native_factory_value_contract_verified']
assert report['controller_lock_acquired'] and not report['snapshot_invoked'] and not report['resource_binding_verified']
result = report['acquisition']
assert result['pid'] == 50825 and result['returncode'] == 0 and result['stderr'] == '' and result['owned_child_waited']
rows = [json.loads(line) for line in result['stdout'].splitlines()]
assert rows == report['events']
assert rows[0]['viewable_layout'] == dict(size=48, stride=48)
assert rows[0]['geometry_layout'] == dict(size=40, stride=40)
created = [r for r in rows if r.get('event') == 'viewable-created']
assert [r['case'] for r in created] == ['scale2', 'scale1', 'zero-id']
assert [r['scale_factor'] for r in created] == [2, 1, 2]
assert [r['zero_id'] for r in created] == [False, False, True]
assert all(r['size_in_pixels'] == [6, 4] and r['corner_radius'] == 0 and r['supplied_id_preserved']
           and r['input_weak_zero'] and r['public_surface_owner_release_calls'] == 1 and not r['snapshot_invoked'] for r in created)
assert rows[-2] == dict(event='viewable-threw', case='missing-id', input_weak_zero=True)
assert rows[-1] == dict(event='completed', live_canvas_verified=False, native_factory_calls=4, native_throws=1,
                       public_surface_owner_release_calls=1, resource_binding_verified=False, snapshot_invoked=False,
                       successes=3, weak_after_borrowed_call=4, weak_before=4, weak_scope_ended=4)
negative = report['wrong_uuid_control']
assert negative['pid'] == 50827 and negative['returncode'] == 65 and negative['stderr'] == '' and negative['owned_child_waited']
assert json.loads(negative['stdout']) == dict(event='rejected', reason='loaded-image-uuid', type_metadata_queried=False)
for path, expected in report['source_sha256'].items():
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected, path
print('Retained native factory/geometry/weak-scope controls and original source seals pass; no native reacquisition.')
