#!/usr/bin/env python3
"""Actual current private Canvas async snapshot resource-consumer controls."""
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
    'PreviewsDeveloperTools': '3cf3351b6c149fac7caa08bbe32ad475869f09e1980a097df6fd67d7d9dfec08',
    'PreviewsPipeline': '4c94878f1d7ceff421e2e3231b80f735273e6da8023c409a8bea3d752fc603fb',
    'PreviewsMessagingHost': 'a3ca9d560e6a6ea06e6454a1c4f2812c7a23f474991a0caf811030f40b11a8e0',
    'PreviewsFoundationHost': '80b34abeda06c019dcba8c7d89d0c6e10cd33092c549e9148df4027f4dcabb9c',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    identity = HERE.parent / 'native-canvas-runtime/identity.c'
    sources = [identity, HERE.parent / 'native-canvas-qualification/identity.h',
               *[HERE / name for name in ['probe.swift', 'surface.m', 'bridge.h', 'run.py', 'README.md']],
               *[HERE.parent / 'native-canvas-snapshot-abi' / n for n in ['bridge.c','bridge.s','bridge.h','Invoke.swift']]]
    report = dict(state='running', image_sha256=PINS, snapshot_invoked=False, resource_binding_verified=False,
                  source_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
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
            for index, path in enumerate([identity, HERE / 'surface.m', HERE.parent / 'native-canvas-snapshot-abi/bridge.c', HERE.parent / 'native-canvas-snapshot-abi/bridge.s']):
                obj = args.output / (str(index) + '.o')
                run_tool(['/usr/bin/xcrun', 'clang', '-target', report['deployment_target'], '-c', str(path), '-o', str(obj)], timeout=10, env=environment)
                objects.append(str(obj))
            exe = args.output / 'native-snapshot'
            fixture = ROOT / 'tools/re/rust/canvas-core/tests/fixtures/iosurface-snapshot'
            for name in ['expected-snapshot.bin', 'expected-output.rgba']:
                (args.output / name).write_bytes((fixture / name).read_bytes())
            report['fixture_sha256'] = {n: hashlib.sha256((fixture / n).read_bytes()).hexdigest() for n in ['expected-snapshot.bin','expected-output.rgba']}
            run_tool(['/usr/bin/xcrun', 'swiftc', '-parse-as-library', '-target', report['deployment_target'],
                      '-module-cache-path', str(args.output / 'module-cache'), '-import-objc-header', str(HERE / 'bridge.h'),
                      str(HERE / 'probe.swift'), str(HERE.parent / 'native-canvas-snapshot-abi/Invoke.swift'), *objects, '-framework', 'IOSurface',
                      '-Xlinker', '-rpath', '-Xlinker', '/Applications/Xcode.app/Contents', '-o', str(exe)],
                     timeout=30, limit=64 * 1024 * 1024, env=environment)
            guard_images()
            wrapper = ('import subprocess,json,sys;'
                       'p=subprocess.Popen(sys.argv[1:],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);'
                       'out,err=p.communicate();'
                       'print(json.dumps(dict(pid=p.pid,returncode=p.returncode,stdout=out,stderr=err,owned_child_waited=True)))')
            result = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe), str(args.output)], timeout=8, env=environment))
            report['acquisition'] = result
            assert result['returncode'] == 0 and result['stderr'] == ''
            rows = [json.loads(line) for line in result['stdout'].splitlines()]
            report['events'] = rows
            assert rows[0]['event'] == 'qualified' and rows[0]['async_context_size'] >= 48
            assert rows[1] == dict(event='snapshot', native_snapshot_calls=1, width=3, height=2, provider_bytes=128, complete_fixture_equal=True)
            final = rows[-1]
            assert final['native_snapshot_calls'] == 3 and final['model_scopes_ended'] == 2
            assert rows[2] == dict(event='source-change', native_snapshot_calls=2, complete_changed_bytes_equal=128, first_snapshot_unchanged=True)
            assert (args.output / 'changed-snapshot.bin').read_bytes() == bytes([0x19]) * 128
            assert final['zero_id_nil'] and final['source_mutation_isolated'] and final['public_surface_owner_release_calls'] == 1
            assert final['provider_bytes_equal'] == 128 and final['public_drawing_bytes_equal'] == 56
            for actual, expected in [('snapshot.bin','expected-snapshot.bin'), ('output.rgba','expected-output.rgba')]:
                assert (args.output / actual).read_bytes() == (args.output / expected).read_bytes()
            negative = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe), str(args.output), 'bad-uuid'], timeout=8, env=environment))
            report['wrong_uuid_control'] = negative
            assert negative['returncode'] == 65 and negative['stderr'] == ''
            assert json.loads(negative['stdout']) == dict(event='rejected', reason='loaded-image-uuid', native_snapshot_calls=0, type_metadata_queried=False)
            report.update(state='passed', snapshot_invoked=True, resource_binding_verified=True,
                          private_snapshot_resource_consumer_verified=True, live_canvas_verified=False,
                          swiftui_rendering_verified=False, portable_apple_swiftui_verified=False)
    except Exception as error:
        report.update(state='failed', error=str(error), cleanup=getattr(error, 'cleanup', {}))
        raise
    finally:
        (args.output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ['state','snapshot_invoked','resource_binding_verified','live_canvas_verified']}))


if __name__ == '__main__':
    main()
