#!/usr/bin/env python3
"""Actual Linux component HTTP/watch lifecycle; no browser or native runtime."""
import hashlib
import http.client
import json
import os
import platform
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/opt/libre-canvas')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    report = {'state': 'running', 'scope': 'Linux HTTP server, real file watch and Node WASM; not browser DOM/input', 'http': [], 'phases': []}
    process = None
    work = None
    streams = []
    deadline = time.monotonic() + 150
    try:
        if platform.system() != 'Linux' or os.geteuid() == 0:
            raise RuntimeError('non-root-linux-required')
        sys.path.insert(0, str(ROOT / 'packages/canvas-dev'))
        from portable_toolchain import run_tool
        work = Path('/work') / ('http-check-' + str(time.time_ns()))
        work.mkdir()
        source = work / 'Preview.swift'
        original = (ROOT / 'examples/wasm-environment/Environment.swift').read_bytes()
        source.write_bytes(original)
        output = work / 'server.log'
        error = work / 'server.stderr'
        streams = [output.open('wb'), error.open('wb')]
        process = subprocess.Popen([sys.executable, str(ROOT / 'component.py'), str(source),
            '--view-library', '--listen', '0.0.0.0', '--port', '0', '--work-dir', str(work / 'session')],
            stdout=streams[0], stderr=streams[1])
        while not output.read_text().strip():
            if process.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError('owned-server-start-failed')
            time.sleep(.05)
        launch = json.loads(output.read_text().splitlines()[0])
        assert launch['pid'] == process.pid and launch['source'] == str(source)
        authority = launch['url'].removeprefix('http://')
        host, port = authority.split(':')
        assert host == '127.0.0.1'
        token = None
        report['owned_server_pid'] = process.pid

        def request(method, path, value=None, overrides=None):
            headers = {'Host': authority}
            if method == 'POST':
                headers.update({'Origin': 'http://' + authority, 'X-Canvas-Token': token or '', 'Content-Type': 'application/json'})
            headers.update(overrides or {})
            connection = http.client.HTTPConnection(host, int(port), timeout=2)
            try:
                connection.request(method, path, body=json.dumps(value).encode() if value is not None else None, headers=headers)
                response = connection.getresponse()
                return response.status, response.read(), response.getheader('Content-Type')
            finally:
                connection.close()

        def snapshot():
            status, data, _ = request('GET', '/api/session')
            assert status == 200
            return json.loads(data)

        def wait(state, source_hash, generation=0):
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError('owned-server-exited')
                value = snapshot()
                frame = value.get('frame')
                if value['state'] == state and value['source_sha256'] == source_hash:
                    if state == 'error' or (frame and frame['source_sha256'] == source_hash and frame['instance_generation'] > generation):
                        return value
                time.sleep(.05)
            raise TimeoutError('HTTP qualification150s deadline')

        first = wait('ready', digest(original))
        token = first['token']
        assert first['backend'] == 'portable' and not first['source_editable']
        assert not first['execution']['apple_sdk_required']
        report['phases'].append({'name': 'initial', 'frame': first['frame']})
        status, module, mime = request('GET', '/artifact/' + first['frame']['sha256'])
        assert status == 200 and mime == 'application/wasm' and digest(module) == first['frame']['sha256']
        served = work / 'served.wasm'
        served.write_bytes(module)
        execution = json.loads(run_tool(['/usr/bin/node', str(ROOT / 'examples/wasm-environment/check.mjs'), str(served)], timeout=5, limit=1024*1024))
        assert execution['state'] == 'passed' and execution['imports'] == 0 and execution['module_sha256'] == digest(module)
        report['served_execution'] = execution
        for name, method, path, value, headers, expected in [
            ('wrong-host', 'GET', '/api/session', None, {'Host': 'untrusted.invalid'}, 403),
            ('wrong-origin', 'POST', '/api/environment', first['config'], {'Origin': 'http://untrusted.invalid'}, 403),
            ('wrong-token', 'POST', '/api/environment', first['config'], {'X-Canvas-Token': 'invalid'}, 403),
            ('readonly-source', 'POST', '/api/source', {'source': 'invalid', 'expected_sha256': digest(original)}, {}, 403),
            ('native-input', 'POST', '/api/input', {}, {}, 403),
            ('native-capture', 'POST', '/api/capture-current', {}, {}, 403),
            ('native-recapture', 'POST', '/api/recapture', {}, {}, 403),
            ('missing-artifact', 'GET', '/artifact/' + '0'*64, None, {}, 404),
        ]:
            status, _, _ = request(method, path, value, headers)
            assert status == expected, name
            report['http'].append({'control': name, 'status': status})
        assert source.read_bytes() == original and snapshot()['config'] == first['config']
        config = {**first['config'], 'appearance': 'dark', 'color_scheme': 'dark', 'scale': 1, 'chrome': True}
        assert request('POST', '/api/environment', config)[0] == 200
        presented = snapshot()
        assert presented['frame']['sha256'] == first['frame']['sha256']
        assert presented['frame']['color_scheme'] == 'dark' and presented['frame']['scale'] == 1 and presented['frame']['chrome']
        assert request('POST', '/api/environment', {**config, 'scale': 3})[0] == 400
        assert snapshot()['config'] == presented['config']
        report['presentation'] = {'accepted': 200, 'invalid': 400, 'module_unchanged': True, 'scope': 'HTTP frame metadata only; no browser appearance claim'}
        changed = original.replace(b'.padding(4)', b'.padding(3)', 1)
        assert changed != original
        source.write_bytes(changed)
        rebuilt = wait('ready', digest(changed), first['frame']['instance_generation'])
        assert rebuilt['frame']['pixel_sha256'] != first['frame']['pixel_sha256']
        report['phases'].append({'name': 'real-file-change', 'frame': rebuilt['frame']})
        broken = changed + b'\nthis is invalid Swift\n'
        source.write_bytes(broken)
        failed = wait('error', digest(broken))
        assert failed['frame'] == rebuilt['frame']
        report['phases'].append({'name': 'compile-failure-last-good', 'frame': failed['frame'], 'diagnostic': failed['error'].replace(str(work), '<owned>').replace(str(ROOT), '<repository>')[-2400:]})
        source.write_bytes(original)
        restored = wait('ready', digest(original), rebuilt['frame']['instance_generation'])
        assert restored['frame']['pixel_sha256'] == first['frame']['pixel_sha256']
        report['phases'].append({'name': 'source-restored', 'frame': restored['frame']})
        assert request('POST', '/api/refresh', {})[0] == 200
        refreshed = wait('ready', digest(original), restored['frame']['instance_generation'])
        report['phases'].append({'name': 'authorized-refresh', 'frame': refreshed['frame']})
        report['state'] = 'passed'
    except Exception as error:
        report.update(state='failed', error_type=type(error).__name__, error=str(error))
    finally:
        if process is not None:
            forced = False
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                forced = True
                process.kill()
                process.wait(timeout=2)
            final = work / 'session/final.json'
            cleanup = json.loads(final.read_text()) if final.exists() else None
            report['cleanup'] = {'root_reaped': True, 'returncode': process.returncode, 'forced': forced,
                                 'watcher_alive': cleanup.get('watcher_alive') if cleanup else None}
            if forced or process.returncode != 0 or not cleanup or cleanup['watcher_alive']:
                report.update(state='failed', cleanup_error='graceful-server-cleanup-not-established')
        for stream in streams:
            stream.close()
        print('LIBRE_CANVAS_HTTP=' + json.dumps(report), flush=True)
    return 0 if report['state'] == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
