#!/usr/bin/env python3
"""Owned actual native one-way XPC frame payload and private snapshot consumer controls."""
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
               *[HERE / n for n in ['consumer.swift','main.swift','peer.m','bridge.s','bridge.h','source.py','run.py','README.md']],
               *[HERE.parent / 'native-canvas-snapshot-abi' / n for n in ['bridge.c','bridge.s','bridge.h','Invoke.swift']],
               HERE.parent / 'native-canvas-snapshot/surface.m', HERE.parent / 'native-canvas-snapshot/bridge.h']
    report = dict(state='running', image_sha256=PINS, native_transport_invoked=False,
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
            from source import qualify_source
            report['current_source_interface'] = qualify_source()
            sdk = run_tool(['/usr/bin/xcrun', '--sdk', 'macosx', '--show-sdk-version'], timeout=5).decode().strip()
            assert int(sdk.split('.')[0]) >= 27
            report.update(sdk=sdk, deployment_target='arm64-apple-macos27.0')
            objects = []
            for index, path in enumerate([identity, HERE / 'peer.m', HERE / 'bridge.s', HERE.parent / 'native-canvas-snapshot/surface.m', HERE.parent / 'native-canvas-snapshot-abi/bridge.c', HERE.parent / 'native-canvas-snapshot-abi/bridge.s']):
                obj = args.output / (str(index) + '.o')
                flags = ['-fobjc-arc','-fblocks'] if path.suffix == '.m' else []
                run_tool(['/usr/bin/xcrun', 'clang', '-target', report['deployment_target'], *flags, '-c', str(path), '-o', str(obj)], timeout=10, env=environment)
                objects.append(str(obj))
            exe = args.output / 'native-xpc-frame'
            fixture = ROOT / 'tools/re/rust/canvas-core/tests/fixtures/iosurface-snapshot'
            for name in ['expected-snapshot.bin', 'expected-output.rgba']:
                (args.output / name).write_bytes((fixture / name).read_bytes())
            report['fixture_sha256'] = {n: hashlib.sha256((fixture / n).read_bytes()).hexdigest() for n in ['expected-snapshot.bin','expected-output.rgba']}
            run_tool(['/usr/bin/xcrun', 'swiftc', '-parse-as-library', '-target', report['deployment_target'],
                      '-module-cache-path', str(args.output / 'module-cache'), '-import-objc-header', str(HERE / 'bridge.h'),
                      str(HERE / 'consumer.swift'), str(HERE / 'main.swift'), str(HERE.parent / 'native-canvas-snapshot-abi/Invoke.swift'), *objects, '-framework', 'IOSurface',
                      '-Xlinker', '-rpath', '-Xlinker', '/Applications/Xcode.app/Contents', '-o', str(exe)],
                     timeout=30, limit=64 * 1024 * 1024, env=environment)
            guard_images()
            wrapper = ('import subprocess,json,sys;'
                       'p=subprocess.Popen(sys.argv[1:],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);'
                       'out,err=p.communicate();'
                       'print(json.dumps(dict(pid=p.pid,returncode=p.returncode,stdout=out,stderr=err,owned_child_waited=True)))')
            for profile in ['valid','missing-id','bad-uuid']:
                result = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe), str(args.output), profile], timeout=8, env=environment))
                report[profile] = result
                assert result['returncode'] == (65 if profile == 'bad-uuid' else 0) and result['stderr'] == ''
                rows = [json.loads(line) for line in result['stdout'].splitlines()]
                if profile == 'bad-uuid':
                    assert rows == [dict(event='rejected',reason='loaded-services-uuid',native_transport_invoked=False,type_metadata_queried=False)]
                    continue
                report[profile]['events'] = rows
                final = rows[-1]
                assert final['event']=='completed' and final['profile']==profile
                assert final['native_oneway_send_exercised'] and final['public_sdk_receiver'] and not final['native_receiver_exercised']
                assert final['native_snapshot_calls'] == (1 if profile=='valid' else 0)
                assert final['native_factory_threw'] == (profile=='missing-id')
                assert final['public_surface_owner_release_calls']==1
                assert rows[-2] == dict(event='native-cleaned',native_object_weak_zero=True,sdk_cancel_calls=3)
                wire = [r for r in rows if r.get('event')=='wire-received']
                assert len(wire)==1 and wire[0]['complete_semantic_dictionary_equal'] and wire[0]['observed_dictionaries']==1
            assert (args.output/'snapshot.bin').read_bytes()==(args.output/'expected-snapshot.bin').read_bytes()
            report.update(state='passed',native_transport_invoked=True,native_oneway_transport_verified=True,
                          owned_wire_to_private_snapshot_verified=True,native_receiver_verified=False,
                          production_frame_envelope_verified=False,live_canvas_verified=False,swiftui_rendering_verified=False)
    except Exception as error:
        report.update(state='failed', error=str(error), cleanup=getattr(error, 'cleanup', {}))
        raise
    finally:
        (args.output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k:report[k] for k in ['state','native_oneway_transport_verified','owned_wire_to_private_snapshot_verified','live_canvas_verified']}))


if __name__ == '__main__':
    main()
