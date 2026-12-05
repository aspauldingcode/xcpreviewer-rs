#!/usr/bin/env python3
"""Resolve the relay field type, optionally observe a no-copy scalar callback."""
import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'packages/canvas-dev'))
from portable_toolchain import run_tool

spec = importlib.util.spec_from_file_location('receiver_qualification', HERE.parent / 'native-canvas-receiver-qualification/run.py')
qualification = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qualification)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--observe', action='store_true', help='Run the separate no-copy scalar callback diagnostic')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    report = dict(state='running', receive_invoked=False)
    environment = {k: v for k, v in os.environ.items() if not k.startswith('DYLD_')}
    preflight = HERE.parent / 'native-canvas-receiver-qualification/metadata.swift'
    source = args.output / 'main.swift'
    source.write_text(preflight.read_text() + '\n' + (HERE / 'field.swift').read_text()
                      + ('\n' + (HERE / 'observe.swift').read_text() if args.observe else ''))
    try:
        with (ROOT / 'research/state/controller.lock').open('a+') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            report['controller_lock_acquired'] = True
            for name, expected in qualification.PINS.items():
                image = Path('/Applications/Xcode.app/Contents/SharedFrameworks') / (name + '.framework/Versions/A') / name
                assert hashlib.sha256(image.read_bytes()).hexdigest() == expected, name
            sdk = run_tool(['/usr/bin/xcrun', '--sdk', 'macosx', '--show-sdk-version'], timeout=5).decode().strip()
            assert int(sdk.split('.')[0]) >= 27
            report.update(sdk=sdk, deployment_target='arm64-apple-macos27.0')
            obj, exe = args.output / 'identity.o', args.output / 'field'
            run_tool(['/usr/bin/xcrun', 'clang', '-target', report['deployment_target'], '-c',
                      str(ROOT / 'tools/re/native-canvas-runtime/identity.c'), '-o', str(obj)], timeout=10, env=environment)
            objects = [str(obj)]
            if args.observe:
                for name in ['carrier.m', 'observe.c', 'observe.s']:
                    output = args.output / (name + '.o')
                    run_tool(['/usr/bin/xcrun', 'clang', '-target', report['deployment_target'], '-c',
                              str(HERE / name), '-o', str(output)], timeout=10, env=environment)
                    objects.append(str(output))
            header = HERE / 'observe.h' if args.observe else ROOT / 'tools/re/native-canvas-qualification/identity.h'
            run_tool(['/usr/bin/xcrun', 'swiftc', '-target', report['deployment_target'],
                      '-module-cache-path', str(args.output / 'module-cache'), '-import-objc-header',
                      str(header), str(source), *objects,
                      '-Xlinker', '-rpath', '-Xlinker', '/Applications/Xcode.app/Contents', '-o', str(exe)],
                     timeout=30, limit=64 * 1024 * 1024, env=environment)
            wrapper = ('import subprocess,json,sys;'
                       'p=subprocess.Popen(sys.argv[1:],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);'
                       'out,err=p.communicate();'
                       'print(json.dumps(dict(pid=p.pid,returncode=p.returncode,stdout=out,stderr=err,owned_child_waited=True)))')
            acquired = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe)], timeout=8, env=environment))
            report['acquisition'] = acquired
            assert acquired['returncode'] == 0 and acquired['stderr'] == ''
            rows = [json.loads(line) for line in acquired['stdout'].splitlines()]
            assert rows[1]['event'] == 'relay-field-contract' and rows[1]['field'] == 'messageRelay'
            assert rows[1]['receive_invoked'] is False
            state = 'passed'
            if args.observe:
                callbacks = [r for r in rows if r.get('event') == 'scalar-callback']
                assert [r['case'] for r in callbacks] == ['dictionary', 'malformed-bytes', 'array-root']
                assert rows[-1]['event'] == 'scalar-completed' and rows[-1]['callback_count'] == 3
                assert all(r['carrier_weak_zero'] is True for r in callbacks)
                report['receive_invoked'] = True
                report['scalar_shape_matches_expected'] = all(r['tag_byte_16'] == 1 and r['native_enum_case'] == 1 for r in callbacks)
                if not report['scalar_shape_matches_expected']:
                    state = 'observed-with-shape-mismatch'
                negative = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe)], timeout=8,
                                               env=dict(environment, LIBRE_CANVAS_EXPECT_RELAY_TYPE='unsupported relay')))
                report['wrong_relay_type_control'] = negative
                assert negative['returncode'] == 65 and negative['stderr'] == ''
                rejected = json.loads(negative['stdout'].splitlines()[-1])
                assert rejected == dict(event='rejected', reason='relay callable contract', receive_invoked=False)
            sources = [preflight, HERE / 'field.swift', Path(__file__)]
            if args.observe:
                sources += [HERE / f for f in ['observe.swift', 'observe.c', 'observe.s', 'observe.h', 'carrier.m']]
            report.update(state=state, events=rows, source_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in sources})
    except Exception as error:
        report.update(state='failed', error=str(error), cleanup=getattr(error, 'cleanup', {}))
        raise
    finally:
        (args.output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
