#!/usr/bin/env python3
"""Read retained native reply traces/source seals; no native execution."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
report = json.loads((HERE / 'runtime.json').read_text())
assert report['state'] == 'passed' and report['reply_contract_verified'] and report['controller_lock_acquired']
assert not report['live_canvas_verified']
assert [p['mode'] for p in report['profiles']] == ['unit', 'drop']
for profile, pid in zip(report['profiles'], [43384, 43387]):
    result = profile['acquisition']
    assert result['pid'] == pid and result['returncode'] == 0 and result['stderr'] == '' and result['owned_child_waited']
    rows = [json.loads(line) for line in result['stdout'].splitlines()]
    assert rows == profile['events']
    retained, action, final = rows[-3:]
    assert retained['handler_weak_live'] and retained['descriptor_live'] and retained['incoming_carrier_weak_live']
    assert retained['encoded_callbacks'] == 0 and action['handler_weak_live']
    if profile['mode'] == 'unit':
        assert action['encoded_callbacks'] == action['context_match'] == action['payload_present'] == action['empty_dictionary'] == 1
        assert action['error_present'] == 0
    else:
        assert action['encoded_callbacks'] == action['payload_present'] == action['error_present'] == 0
    assert final['captures'] == final['native_reply_destructions'] == final['context_deinits'] == final['descriptor_closes'] == 1
    assert final['handler_weak_zero'] and final['incoming_carrier_weak_zero'] and final['descriptor_closed']
    assert final['encoded_callbacks'] == (1 if profile['mode'] == 'unit' else 0)
    assert not final['live_canvas_verified'] and not final['eventual_quiescence_verified']
negative = report['wrong_relay_type_control']
assert negative['pid'] == 43389 and negative['returncode'] == 65 and negative['stderr'] == '' and negative['owned_child_waited']
assert json.loads(negative['stdout'].splitlines()[-1]) == dict(event='rejected', reason='relay callable contract', receive_invoked=False)
for path, expected in report['source_sha256'].items():
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected, path
print('Retained native reply/handler/descriptor controls and original source seals pass; no native reacquisition.')
