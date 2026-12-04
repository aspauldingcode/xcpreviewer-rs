#!/usr/bin/env python3
"""Qualify the current receiver before any message-delivery experiment."""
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
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    report = dict(state='running', image_sha256=PINS, controls=[])
    environment = {k: v for k, v in os.environ.items() if not k.startswith('DYLD_')}
    wrapper = ('import subprocess,json,sys;'
               'p=subprocess.Popen(sys.argv[1:],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);'
               'out,err=p.communicate();'
               'print(json.dumps(dict(pid=p.pid,returncode=p.returncode,stdout=out,stderr=err,owned_child_waited=True)))')
    try:
        with (ROOT / 'research/state/controller.lock').open('a+') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            report['controller_lock_acquired'] = True
            for name, expected in PINS.items():
                image = Path('/Applications/Xcode.app/Contents/SharedFrameworks') / (name + '.framework/Versions/A') / name
                assert hashlib.sha256(image.read_bytes()).hexdigest() == expected, name
            sdk = run_tool(['/usr/bin/xcrun', '--sdk', 'macosx', '--show-sdk-version'], timeout=5).decode().strip()
            assert int(sdk.split('.')[0]) >= 27
            report.update(sdk=sdk, deployment_target='arm64-apple-macos27.0')
            obj, exe = args.output / 'identity.o', args.output / 'metadata'
            run_tool(['/usr/bin/xcrun', 'clang', '-target', report['deployment_target'], '-c',
                      str(ROOT / 'tools/re/native-canvas-runtime/identity.c'), '-o', str(obj)], timeout=10, env=environment)
            run_tool(['/usr/bin/xcrun', 'swiftc', '-target', report['deployment_target'],
                      '-module-cache-path', str(args.output / 'module-cache'), '-import-objc-header',
                      str(ROOT / 'tools/re/native-canvas-qualification/identity.h'), str(HERE / 'metadata.swift'),
                      str(obj), '-Xlinker', '-rpath', '-Xlinker', '/Applications/Xcode.app/Contents',
                      '-o', str(exe)], timeout=30, limit=64 * 1024 * 1024, env=environment)
            for mode, extra, expected_code in [('normal', [], 0), ('wrong-uuid', ['0' * 32], 65)]:
                result = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe), *extra], timeout=7, env=environment))
                report['controls'].append(dict(mode=mode, **result))
                assert result['returncode'] == expected_code and result['stderr'] == ''
                value = json.loads(result['stdout'])
                assert value['state'] == ('passed' if expected_code == 0 else 'rejected')
                if expected_code:
                    assert value['receiver_metadata_queried'] is False
                else:
                    assert value['receiver_methods_invoked'] is False
            report.update(state='passed', receiver_behavior_verified=False,
                          source_sha256=hashlib.sha256((HERE / 'metadata.swift').read_bytes()).hexdigest())
    except Exception as error:
        report.update(state='failed', error=str(error), cleanup=getattr(error, 'cleanup', {}))
        raise
    finally:
        (args.output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
