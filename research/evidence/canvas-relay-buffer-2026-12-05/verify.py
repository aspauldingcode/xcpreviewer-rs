#!/usr/bin/env python3
"""Read retained native evidence and source seals; does not execute native code."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
report = json.loads((HERE / 'runtime.json').read_text())
assert report['state'] == 'passed' and report['native_buffer_contract_verified']
assert report['controller_lock_acquired'] and not report['live_canvas_verified']
positive = report['acquisition']
assert positive['pid'] == 38637 and positive['returncode'] == 0
assert positive['stderr'] == '' and positive['owned_child_waited']
rows = [json.loads(line) for line in positive['stdout'].splitlines()]
assert rows == report['events']
parsed = [r for r in rows if r.get('event') == 'buffer-parsed']
assert [r['case'] for r in parsed] == ['dictionary', 'malformed-bytes', 'array-root']
assert [r['accepted'] for r in parsed] == [True, False, False]
assert parsed[0]['dictionary'] == dict(owned='native-buffer', number=7, payload_hex='410042ff',
                                      items=['alpha', 'beta'], geometry=dict(width=2, height=1))
assert [r['callback_count'] for r in parsed] == [1, 2, 3]
assert [r['native_copy_destructions'] for r in parsed] == [1, 2, 3]
assert [r['native_error_releases'] for r in parsed] == [0, 1, 2]
assert all(r['carrier_weak_zero'] and r['copy_live_after_creator_and_receive_call']
           and not r['owned_copy_present_after_release'] for r in parsed)
assert rows[-1] == dict(event='buffer-completed', live_canvas_verified=False, native_captures=3,
                       native_copy_destructions=3, native_errors_released=2, native_parses=3,
                       owned_copy_present=False, parse_successes=1, stream_byte_parity_verified=False)
negative = report['wrong_relay_type_control']
assert negative['pid'] == 38639 and negative['returncode'] == 65
assert negative['stderr'] == '' and negative['owned_child_waited']
assert json.loads(negative['stdout'].splitlines()[-1]) == dict(event='rejected', reason='relay callable contract', receive_invoked=False)
for path, expected in report['source_sha256'].items():
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected, path
print('Retained native buffer/parser controls and original source seals pass; no native reacquisition.')
