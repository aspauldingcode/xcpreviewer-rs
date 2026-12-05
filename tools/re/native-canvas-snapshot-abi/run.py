#!/usr/bin/env python3
"""Qualify an original async snapshot adapter, without invoking Apple private code."""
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=False)
    report = dict(state='running', private_snapshot_invoked=False,
                  deployment_target='arm64-apple-macos27.0',
                  source_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in HERE.iterdir() if p.is_file()})
    env = {k: v for k, v in os.environ.items() if not k.startswith('DYLD_')}
    try:
        with (ROOT / 'research/state/controller.lock').open('a+') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            report['controller_lock_acquired'] = True
            report['sdk'] = run_tool(['/usr/bin/xcrun', '--sdk', 'macosx', '--show-sdk-version'], timeout=5, env=env).decode().strip()
            assert int(report['sdk'].split('.')[0]) >= 27
            report['compiler'] = run_tool(['/usr/bin/xcrun', 'swiftc', '--version'], timeout=5, env=env).decode().strip()
            objects = []
            for name in ['bridge.c', 'bridge.s']:
                obj = output / (name + '.o')
                run_tool(['/usr/bin/xcrun', 'clang', '-target', report['deployment_target'], '-c', str(HERE / name), '-o', str(obj)], timeout=10, env=env)
                objects.append(str(obj))
            args = ['/usr/bin/xcrun', 'swiftc', '-parse-as-library', '-enable-library-evolution',
                    '-module-name', 'SnapshotABIControl', '-target', report['deployment_target'],
                    '-module-cache-path', str(output / 'module-cache'),
                    '-import-objc-header', str(HERE / 'bridge.h'),
                    *[str(HERE / n) for n in ['Control.swift', 'Invoke.swift', 'Main.swift']]]
            ir = output / 'Combined.ll'
            run_tool([*args, '-whole-module-optimization', '-emit-ir', '-o', str(ir)], timeout=30, limit=64 * 1024 * 1024, env=env)
            text = ir.read_text()
            assert '@owned_original_async_snapshotTu' in text and 'swiftasync' in text and 'swiftself' in text
            report['original_compiler_ir_sha256'] = hashlib.sha256(ir.read_bytes()).hexdigest()
            exe = output / 'original-control'
            run_tool([*args, *objects, '-Xlinker', '-export_dynamic', '-o', str(exe)], timeout=30, limit=64 * 1024 * 1024, env=env)
            wrapper = ('import subprocess,json,sys;p=subprocess.Popen(sys.argv[1:],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);'
                       'out,err=p.communicate();print(json.dumps(dict(pid=p.pid,returncode=p.returncode,stdout=out,stderr=err,owned_child_waited=True)))')
            for key, extra, expected in [('acquisition', [], 0), ('entry_mismatch', ['bad-entry'], 65)]:
                result = json.loads(run_tool([sys.executable, '-c', wrapper, str(exe), *extra], timeout=8, env=env))
                report[key] = result
                assert result['returncode'] == expected and result['stderr'] == ''
            rows = [json.loads(line) for line in report['acquisition']['stdout'].splitlines()]
            assert rows[0]['context_size'] >= 16 and rows[0]['thin_function_bytes'] == 8
            cases = rows[1:-1]
            assert len(cases) == 3 and [r['mode'] for r in cases] == [0, 1, 2]
            for index, row in enumerate(cases):
                assert row['image'] == (index == 0) and row['nil'] == (index == 1) and row['expected_error'] == (index == 2)
                assert row['token_weak_zero'] and row['descriptor_closed']
                assert row['token_deinits'] == row['descriptor_closes'] == index + 1
            assert rows[-1]['original_async_cases'] == 3
            assert all(not row['private_snapshot_invoked'] for row in rows)
            assert json.loads(report['entry_mismatch']['stdout'])['event'] == 'expected-entry-rejected'
            report.update(state='passed', original_async_adapter_verified=True)
    except Exception as error:
        report.update(state='failed', error=str(error), cleanup=getattr(error, 'cleanup', {}))
        raise
    finally:
        (output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(state=report['state'], private_snapshot_invoked=False, original_async_cases=3)))


if __name__ == '__main__':
    main()
