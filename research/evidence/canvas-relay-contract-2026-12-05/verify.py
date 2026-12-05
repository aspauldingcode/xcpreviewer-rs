#!/usr/bin/env python3
"""Retained-evidence reader only. Does not execute native code."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
result = json.loads((HERE / 'runtime.json').read_text())
assert result['state'] == 'passed' and result['receive_invoked']
positive = result['acquisition']
assert positive['pid'] == 31740 and positive['returncode'] == 0
assert positive['owned_child_waited'] and positive['stderr'] == ''
rows = [json.loads(line) for line in positive['stdout'].splitlines()]
assert rows == result['events']
assert rows[1]['resolved_type'] == '@Sendable (PreviewsMessagingHost.LazyPropertyList, Swift.Optional<PreviewsMessagingHost.TransportReply>) -> ()'
callbacks = [r for r in rows if r.get('event') == 'scalar-callback']
assert [r['case'] for r in callbacks] == ['dictionary', 'malformed-bytes', 'array-root']
assert [r['count'] for r in callbacks] == [1, 2, 3]
assert all(r['native_enum_case'] == r['tag_byte_16'] == 1 and r['carrier_weak_zero']
           and not r['value_copied_or_reflected'] for r in callbacks)
assert rows[-1]['callback_count'] == 3
assert not rows[-1]['payload_bytes_verified'] and not rows[-1]['lazy_parse_verified']
assert not rows[-1]['live_canvas_verified']
negative = result['wrong_relay_type_control']
assert negative['pid'] == 31746 and negative['returncode'] == 65
assert negative['owned_child_waited'] and negative['stderr'] == ''
assert json.loads(negative['stdout'].splitlines()[-1]) == dict(event='rejected', reason='relay callable contract', receive_invoked=False)
sources = dict(result['source_sha256'], **json.loads((HERE / 'linked-inputs.json').read_text()))
for path, expected in sources.items():
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected, path
print('Retained scalar callback traces and original source seals pass; no native reacquisition.')
