#!/usr/bin/env python3
"""Exercise restricted Linux guest capabilities; never run probes on the Mac host."""
import errno
import json
import os
import platform
import socket
import sys
import tempfile
import time


class BoundaryFailure(RuntimeError):
    pass


def check(report):
    if platform.system() != 'Linux' or os.geteuid() == 0:
        raise BoundaryFailure('non-root-linux-required')
    report['identity'] = {'system': platform.system(), 'uid': os.geteuid()}
    # /var/tmp is on the image root, unlike the explicitly writable tmpfs paths.
    try:
        with tempfile.TemporaryFile(dir='/var/tmp', prefix='libre-canvas-isolation-') as probe:
            probe.write(b'probe')
            probe.flush()
        report['root_write'] = {'denied': False, 'owned_probe_removed': True}
        raise BoundaryFailure('root-write-allowed')
    except OSError as error:
        report['root_write'] = {'denied': True, 'errno': error.errno}
        if error.errno != errno.EROFS:
            raise BoundaryFailure('expected-readonly-filesystem-error') from error
    with tempfile.TemporaryFile(dir='/work', prefix='libre-canvas-isolation-') as probe:
        probe.write(b'probe')
        probe.seek(0)
        if probe.read() != b'probe':
            raise BoundaryFailure('writable-work-roundtrip-failed')
    report['work_roundtrip'] = {'bytes': 5, 'passed': True, 'owned_probe_removed': True}
    with socket.socket() as listener, socket.socket() as client:
        listener.settimeout(1)
        client.settimeout(1)
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        client.connect(listener.getsockname())
        connection, _ = listener.accept()
        with connection:
            connection.settimeout(1)
            client.sendall(b'probe')
            if connection.recv(5) != b'probe':
                raise BoundaryFailure('loopback-roundtrip-failed')
    report['loopback_roundtrip'] = {'bytes': 5, 'passed': True, 'sockets_closed': True}
    began = time.monotonic()
    with socket.socket() as outbound:
        outbound.settimeout(1)
        try:
            # Reserved documentation address; --network none should have no route.
            outbound.connect(('192.0.2.1', 9))
        except OSError as error:
            report['outbound'] = {'denied': True, 'errno': error.errno,
                                  'elapsed_ms': round((time.monotonic() - began) * 1000)}
            if error.errno != errno.ENETUNREACH:
                raise BoundaryFailure('expected-network-unreachable-error') from error
        else:
            report['outbound'] = {'denied': False}
            raise BoundaryFailure('outbound-connect-allowed')


def main():
    report = {'state': 'running', 'scope': 'Specific guest write/socket operations; not universal sandbox proof'}
    try:
        check(report)
        report['state'] = 'passed'
    except Exception as error:
        report.update(state='failed', error_type=type(error).__name__, error=str(error))
    print(json.dumps(report), flush=True)
    return 0 if report['state'] == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
