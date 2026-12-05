#!/usr/bin/env python3
"""Current native two-way reply Unit/drop controls and owned handler lifetime."""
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
               *[HERE / name for name in ['reply.swift', 'reply.m', 'reply.s', 'reply.h', 'run.py', 'README.md']]]
    report = dict(state='running', image_sha256=PINS, profiles=[], reply_contract_verified=False, live_canvas_verified=False,
                  source_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    source = args.output / 'main.swift'
    source.write_text('\n'.join(p.read_text() for p in [preflight, field, HERE / 'reply.swift']))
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
            for index, path in enumerate([identity, carrier, HERE / 'reply.m', HERE / 'reply.s']):
                obj = args.output / (str(index) + '.o')
                run_tool(['/usr/bin/xcrun', 'clang', '-target', report['deployment_target'], '-c', str(path), '-o', str(obj)], timeout=10, env=environment)
                objects.append(str(obj))
            exe = args.output / 'reply-runtime'
            run_tool(['/usr/bin/xcrun', 'swiftc', '-target', report['deployment_target'],
                      '-module-cache-path', str(args.output / 'module-cache'), '-import-objc-header', str(HERE / 'reply.h'),
                      str(source), *objects, '-Xlinker', '-rpath', '-Xlinker', '/Applications/Xcode.app/Contents', '-o', str(exe)],
                     timeout=30, limit=64 * 1024 * 1024, env=environment)
            guard_images()
            wrapper = ('import subprocess,json,sys;'
                       'p=subprocess.Popen(sys.argv[1:],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);'
                       'out,err=p.communicate();'
                       'print(json.dumps(dict(pid=p.pid,returncode=p.returncode,stdout=out,stderr=err,owned_child_waited=True)))')
            for mode in ['unit', 'drop']:
                result = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe)], timeout=8,
                                             env=dict(environment, LIBRE_CANVAS_REPLY_MODE=mode)))
                profile = dict(mode=mode, acquisition=result)
                report['profiles'].append(profile)
                assert result['returncode'] == 0 and result['stderr'] == ''
                rows = [json.loads(line) for line in result['stdout'].splitlines()]
                profile['events'] = rows
                retained, action, final = rows[-3:]
                assert retained['event'] == 'reply-retained' and retained['handler_weak_live'] and retained['descriptor_live']
                assert retained['encoded_callbacks'] == 0
                assert action['event'] == 'reply-action' and action['encoded_callbacks'] == (1 if mode == 'unit' else 0)
                if mode == 'unit':
                    assert action['payload_present'] == action['empty_dictionary'] == action['context_match'] == 1
                    assert action['error_present'] == 0
                assert final['event'] == 'reply-completed' and final['captures'] == final['native_reply_destructions'] == 1
                assert final['handler_weak_zero'] and final['descriptor_closed'] and final['descriptor_closes'] == final['context_deinits'] == 1
                assert final['encoded_callbacks'] == (1 if mode == 'unit' else 0)
            negative = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe)], timeout=8,
                                           env=dict(environment, LIBRE_CANVAS_EXPECT_RELAY_TYPE='unsupported relay')))
            report['wrong_relay_type_control'] = negative
            assert negative['returncode'] == 65 and negative['stderr'] == ''
            assert json.loads(negative['stdout'].splitlines()[-1]) == dict(event='rejected', reason='relay callable contract', receive_invoked=False)
            report.update(state='passed', reply_contract_verified=True)
    except Exception as error:
        report.update(state='failed', error=str(error), cleanup=getattr(error, 'cleanup', {}))
        raise
    finally:
        (args.output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
