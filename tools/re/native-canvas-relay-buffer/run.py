#!/usr/bin/env python3
"""Owned native LazyPropertyList buffer copy, post-callback parse and destruction."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'packages/canvas-dev'))
from portable_toolchain import run_tool

PINS = {
    'PreviewsMessagingHost': 'a3ca9d560e6a6ea06e6454a1c4f2812c7a23f474991a0caf811030f40b11a8e0',
    'PreviewsPlatforms': '13eb432339ee98ee90fd3bf0d98c340cd4e369f2cdf3953ac93bd974f2c1f077',
    'PreviewsFoundationHost': '80b34abeda06c019dcba8c7d89d0c6e10cd33092c549e9148df4027f4dcabb9c',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    preflight = HERE.parent / 'native-canvas-receiver-qualification/metadata.swift'
    field = HERE.parent / 'native-canvas-relay-contract/field.swift'
    carrier = HERE.parent / 'native-canvas-relay-contract/carrier.m'
    identity = HERE.parent / 'native-canvas-runtime/identity.c'
    sources = [preflight, field, carrier, identity, HERE.parent / 'native-canvas-qualification/identity.h',
               *[HERE / name for name in ['buffer.swift', 'buffer.c', 'buffer.s', 'buffer.h', 'run.py', 'README.md']]]
    report = dict(state='running', image_sha256=PINS, native_buffer_contract_verified=False, live_canvas_verified=False,
                  source_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    source = args.output / 'main.swift'
    source.write_text('\n'.join(p.read_text() for p in [preflight, field, HERE / 'buffer.swift']))
    environment = {k: v for k, v in os.environ.items() if not k.startswith('DYLD_')}
    try:
        with (ROOT / 'research/state/controller.lock').open('a+') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            report['controller_lock_acquired'] = True
            def guard_images():
                for name, expected in PINS.items():
                    image = Path('/Applications/Xcode.app/Contents/SharedFrameworks') / (name + '.framework/Versions/A') / name
                    assert hashlib.sha256(image.read_bytes()).hexdigest() == expected, name
            guard_images()
            sdk = run_tool(['/usr/bin/xcrun', '--sdk', 'macosx', '--show-sdk-version'], timeout=5).decode().strip()
            assert int(sdk.split('.')[0]) >= 27
            report.update(sdk=sdk, deployment_target='arm64-apple-macos27.0')
            objects = []
            for index, path in enumerate([identity, carrier, HERE / 'buffer.c', HERE / 'buffer.s']):
                obj = args.output / (str(index) + '.o')
                run_tool(['/usr/bin/xcrun', 'clang', '-target', report['deployment_target'], '-c', str(path), '-o', str(obj)], timeout=10, env=environment)
                objects.append(str(obj))
            exe = args.output / 'relay-buffer'
            run_tool(['/usr/bin/xcrun', 'swiftc', '-target', report['deployment_target'],
                      '-module-cache-path', str(args.output / 'module-cache'), '-import-objc-header', str(HERE / 'buffer.h'),
                      str(source), *objects, '-Xlinker', '-rpath', '-Xlinker', '/Applications/Xcode.app/Contents', '-o', str(exe)],
                     timeout=30, limit=64 * 1024 * 1024, env=environment)
            guard_images()
            wrapper = ('import subprocess,json,sys;'
                       'p=subprocess.Popen(sys.argv[1:],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);'
                       'out,err=p.communicate();'
                       'print(json.dumps(dict(pid=p.pid,returncode=p.returncode,stdout=out,stderr=err,owned_child_waited=True)))')
            result = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe)], timeout=8, env=environment))
            report['acquisition'] = result
            assert result['returncode'] == 0 and result['stderr'] == ''
            rows = [json.loads(line) for line in result['stdout'].splitlines()]
            report['events'] = rows
            parsed = [r for r in rows if r.get('event') == 'buffer-parsed']
            assert [r['case'] for r in parsed] == ['dictionary', 'malformed-bytes', 'array-root']
            assert [r['accepted'] for r in parsed] == [True, False, False]
            assert [r['callback_count'] for r in parsed] == [1, 2, 3]
            assert [r['native_copy_destructions'] for r in parsed] == [1, 2, 3]
            assert [r['native_error_releases'] for r in parsed] == [0, 1, 2]
            assert all(r['carrier_weak_zero'] and not r['owned_copy_present_after_release'] for r in parsed)
            assert parsed[0]['dictionary'] == dict(owned='native-buffer', number=7, payload_hex='410042ff', items=['alpha', 'beta'], geometry=dict(width=2, height=1))
            assert rows[-1]['event'] == 'buffer-completed' and rows[-1]['native_copy_destructions'] == 3
            negative = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe)], timeout=8,
                                           env=dict(environment, LIBRE_CANVAS_EXPECT_RELAY_TYPE='unsupported relay')))
            report['wrong_relay_type_control'] = negative
            assert negative['returncode'] == 65 and negative['stderr'] == ''
            assert json.loads(negative['stdout'].splitlines()[-1]) == dict(event='rejected', reason='relay callable contract', receive_invoked=False)
            report.update(state='passed', native_buffer_contract_verified=True)
    except Exception as error:
        report.update(state='failed', error=str(error), cleanup=getattr(error, 'cleanup', {}))
        raise
    finally:
        (args.output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
