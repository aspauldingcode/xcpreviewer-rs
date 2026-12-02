#!/usr/bin/env python3
"""Apple Container qualification fallback when BuildKit cannot execute RUN.

Copies only a generated source context over stdin. Never mounts host paths.
Leaves its uniquely named guest and logs intact for inspection after failures.
"""
import argparse
import io
import subprocess
import sys
import tarfile
from pathlib import Path

IMAGE = 'docker.io/library/swift:6.4.3-noble@sha256:2bc2056cd84d930f86b8a292858f7696b0e469e95d06cd74f4a542666dd32222'
INSTALL = ('timeout 180 apt-get update -qq && timeout 300 env DEBIAN_FRONTEND=noninteractive '
           'apt-get install -y --no-install-recommends python3 python3-pil clang-18 lld-18 nodejs '
           '&& groupadd --gid 10001 canvas && useradd --uid 10001 --gid 10001 --create-home canvas '
           '&& mkdir -p /work /opt/libre-canvas && chown canvas:canvas /work')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True, help='New, uniquely owned container name')
    parser.add_argument('--context', required=True, type=Path, help='NEW source context directory')
    parser.add_argument('--logs', required=True, type=Path, help='NEW host log directory')
    parser.add_argument('--port', type=int, default=59170)
    parser.add_argument('--cpus', type=int, choices=[1,2], default=1)
    parser.add_argument('--kernel', type=Path, required=True, help='Explicit per-guest Linux kernel; does not change system default')
    args = parser.parse_args()
    if not args.name.startswith('libre-canvas-'):
        parser.error('Use an explicitly owned libre-canvas- name')
    if not 1024 <= args.port <= 65535:
        parser.error('Unprivileged port required')
    args.logs.mkdir(parents=True, exist_ok=False)

    def run(label, command, seconds, data=None):
        with (args.logs / (label + '.log')).open('wb') as output:
            subprocess.run(command, input=data, stdout=output, stderr=subprocess.STDOUT,
                           timeout=seconds, check=True)

    run('snapshot', [sys.executable, str(Path(__file__).with_name('prepare-context.py')),
                     str(args.context)], 30)
    run('start', ['container', 'run', '--detach', '--cpus', str(args.cpus), '--memory', '2G',
                  '--name', args.name, '-p', f'127.0.0.1:{args.port}:{args.port}',
                  '--kernel', str(args.kernel.resolve(strict=True)),
                  IMAGE, 'sleep', '86400'], 240)
    run('install', ['container', 'exec', args.name, 'sh', '-c', INSTALL], 510)
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode='w') as stream:
        for path in sorted(args.context.rglob('*')):
            if path.is_file():
                stream.add(path, arcname=str(path.relative_to(args.context)), recursive=False)
    run('copy', ['container', 'exec', '--interactive', args.name,
                 'tar', '-xf', '-', '-C', '/opt/libre-canvas'], 30, archive.getvalue())
    run('read-only-source', ['container', 'exec', args.name,
                            'chmod', '-R', 'a-w', '/opt/libre-canvas'], 10)
    run('inspect', ['container', 'inspect', args.name], 10)
    run('check', ['container', 'exec', '--user', '10001:10001', '--env',
                  'LLVM_BIN=/usr/lib/llvm-18/bin', args.name, 'timeout', '--kill-after=5',
                  '780', 'python3', '/opt/libre-canvas/containers/linux/entrypoint.py', 'check'], 800)
    print('Guest checks passed. Guest retained; serve explicitly as uid10001. Logs:', args.logs)


if __name__ == '__main__':
    main()
