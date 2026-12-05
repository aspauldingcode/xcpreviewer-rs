#!/usr/bin/env python3
"""Observe private native nil-receiver callback entries in an exactly owned debugger target."""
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
               *[HERE / n for n in ['transport.swift','main.swift','peer.m','bridge.s','bridge.h','observer.py','run.py','README.md']],
               HERE.parent / 'native-canvas-xpc-frame/source.py', HERE.parent / 'native-canvas-xpc-frame/consumer.swift',
               *[HERE.parent / 'native-canvas-snapshot-abi' / n for n in ['bridge.c','bridge.s','bridge.h','Invoke.swift']],
               HERE.parent / 'native-canvas-snapshot/surface.m', HERE.parent / 'native-canvas-snapshot/bridge.h']
    report = dict(state='running', image_sha256=PINS, native_event_entries_verified=False,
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
            sys.path.insert(0,str(HERE.parent / 'native-canvas-xpc-frame'))
            from source import qualify_source
            report['current_source_interface'] = qualify_source()
            from source import CurrentCache
            cache=CurrentCache('/System/Volumes/Preboot/Cryptexes/OS/System/Library/dyld')
            base=int(report['current_source_interface']['services_unslid_base'],16)
            assert cache.exports(base)[1]=='72aa1cfd473a3cb8beaa1e3b28096636'
            import struct
            weak_word=struct.unpack('<I',cache.read(base+0x7354,4))[0]
            assert weak_word & 0xff00001f == 0xb4000000, 'current CBZ x0 weak-load result'
            displacement=(weak_word>>5)&0x7ffff
            if displacement & 0x40000: displacement-=0x80000
            assert 0x7354+displacement*4==0x7864, 'current owner-nil branch target'
            report['selected_callback_source']=[dict(offset=hex(offset),bytes=size,sha256=hashlib.sha256(cache.read(base+offset,size)).hexdigest()) for offset,size in [(0x71f0,132),(0x7274,1588),(0xb99c,8),(0x7354,4)]]
            sdk = run_tool(['/usr/bin/xcrun', '--sdk', 'macosx', '--show-sdk-version'], timeout=5).decode().strip()
            assert int(sdk.split('.')[0]) >= 27
            report.update(sdk=sdk, deployment_target='arm64-apple-macos27.0')
            objects = []
            for index, path in enumerate([identity, HERE / 'peer.m', HERE / 'bridge.s', HERE.parent / 'native-canvas-snapshot/surface.m', HERE.parent / 'native-canvas-snapshot-abi/bridge.c', HERE.parent / 'native-canvas-snapshot-abi/bridge.s']):
                obj = args.output / (str(index) + '.o')
                flags = ['-g','-fobjc-arc','-fblocks'] if path.suffix == '.m' else []
                run_tool(['/usr/bin/xcrun', 'clang', '-target', report['deployment_target'], *flags, '-c', str(path), '-o', str(obj)], timeout=10, env=environment)
                objects.append(str(obj))
            exe = args.output / 'native-late-callback'
            fixture = ROOT / 'tools/re/rust/canvas-core/tests/fixtures/iosurface-snapshot'
            for name in ['expected-snapshot.bin', 'expected-output.rgba']:
                (args.output / name).write_bytes((fixture / name).read_bytes())
            report['fixture_sha256'] = {n: hashlib.sha256((fixture / n).read_bytes()).hexdigest() for n in ['expected-snapshot.bin','expected-output.rgba']}
            run_tool(['/usr/bin/xcrun', 'swiftc', '-parse-as-library', '-target', report['deployment_target'],
                      '-module-cache-path', str(args.output / 'module-cache'), '-import-objc-header', str(HERE / 'bridge.h'),
                      str(HERE.parent / 'native-canvas-xpc-frame/consumer.swift'), str(HERE / 'transport.swift'), str(HERE / 'main.swift'), str(HERE.parent / 'native-canvas-snapshot-abi/Invoke.swift'), *objects, '-framework', 'IOSurface',
                      '-Xlinker', '-rpath', '-Xlinker', '/Applications/Xcode.app/Contents', '-o', str(exe)],
                     timeout=30, limit=64 * 1024 * 1024, env=environment)
            guard_images()
            wrapper = ('import subprocess,json,sys;'
                       'p=subprocess.Popen(sys.argv[1:],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);'
                       'out,err=p.communicate();'
                       'print(json.dumps(dict(pid=p.pid,returncode=p.returncode,stdout=out,stderr=err,owned_child_waited=True)))')
            debugger = run_tool(['/usr/bin/xcrun','--find','lldb'],timeout=10,limit=64*1024*1024,env=environment).decode().strip()
            for profile in ['ingress','bad-uuid']:
                folder=args.output/profile;folder.mkdir()
                commands=folder/'commands.txt'
                commands.write_text('settings set target.disable-aslr false\ncommand script import '+str(HERE/'observer.py')+'\nrun\nscript observer.finish(lldb.debugger)\n')
                run_env=dict(environment,OWNED_INGRESS_EXECUTABLE=str(exe),OWNED_INGRESS_DIRECTORY=str(folder))
                command=[debugger,'--no-lldbinit','--batch','--source',str(commands),'--',str(exe),profile]
                capture=('import subprocess,sys,json;'
                         'out=open(sys.argv[1],"wb");err=open(sys.argv[2],"wb");'
                         'p=subprocess.Popen(sys.argv[3:],stdout=out,stderr=err);code=p.wait();'
                         'out.close();err.close();print(json.dumps(dict(debugger_pid=p.pid,returncode=code,owned_debugger_waited=True)))')
                debugger_result=json.loads(run_tool([sys.executable,'-c',capture,str(folder/'debugger.stdout'),str(folder/'debugger.stderr'),*command],timeout=20,limit=64*1024*1024,env=run_env))
                report[profile+'-debugger']=debugger_result
                output=(folder/'debugger.stdout').read_text()
                assert debugger_result['returncode']==0
                trace=json.loads((folder/'debugger-trace.json').read_text())
                helper_rows=[json.loads(line) for line in output.splitlines() if line.startswith('{')]
                report[profile]=trace
                report[profile]['helper_events']=helper_rows
                assert trace['error'] is None and trace['exit_status']==(65 if profile=='bad-uuid' else 0)
                if profile=='bad-uuid':
                    assert not trace['ready'] and not trace['events']
                    assert helper_rows==[dict(event='rejected',reason='loaded-services-uuid',native_transport_invoked=False,type_metadata_queried=False)]
                    continue
                assert trace['ready']
                events=[(r['phase'],r['kind']) for r in trace['events'] if r['phase'] in [1,2] and r['kind'] in ['block-entry','swift-entry']]
                assert events==[(1,'block-entry'),(1,'swift-entry'),(2,'block-entry'),(2,'swift-entry')]
                assert 'dictionary-callback-queue-barrier' in output and 'error-callback-queue-barrier' in output
                assert helper_rows[-3]==dict(event='native-cleaned',native_object_weak_zero=True,sdk_cancel_calls=3)
                assert helper_rows[-1]==dict(event='completed',native_receiver_stays_nil=True,native_receiver_delivery_verified=False,swiftui_rendering_verified=False)
                assert helper_rows[-2]==dict(event='direct-late-returned',native_object_weak_zero=True,original_block_copy_calls=1,original_block_release_calls=1)
                assert [(r['kind'],r.get('owner_nonzero')) for r in trace['events'] if r['phase']==4]==[('block-entry',None),('swift-entry',None),('weak-owner-check',False)]
                assert [r['owner_nonzero'] for r in trace['events'] if r['phase']==1 and r['kind']=='weak-owner-check']==[True]
                assert sum(bool(r.get('actual_block_copy_accepted')) for r in trace['events'])==1
                report['direct_late_native_weak_zero_branch_verified']=True
                report['observed_native_block_entries']=sum(r['kind']=='block-entry' for r in trace['events'])
                report['observed_native_swift_entries']=sum(r['kind']=='swift-entry' for r in trace['events'])
                report['synchronous_callback_queue_boundaries']=2
            report.update(state='passed',native_event_entries_verified=True,registered_native_receiver_verified=False,
                          swiftui_rendering_verified=False)
    except Exception as error:
        report.update(state='failed', error=str(error), cleanup=getattr(error, 'cleanup', {}))
        raise
    finally:
        (args.output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k:report[k] for k in ['state','native_event_entries_verified','registered_native_receiver_verified']}))


if __name__ == '__main__':
    main()
