#!/usr/bin/env python3
"""Owned CLI/HTTP native file-watch controls; never edits a user project."""
import argparse,hashlib,json,os,plistlib,signal,subprocess,sys,tempfile,time,urllib.error,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]


def wait(read,predicate,seconds=65):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        value=read()
        if predicate(value):return value
        time.sleep(.1)
    raise TimeoutError('Read-only native watch phase deadline')


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    private=Path(tempfile.mkdtemp(prefix='canvas-readonly-native-'));source=private/'Source.swift'
    original='import SwiftUI\n@MainActor func makePreview() -> some View { Text("Before external edit").padding().frame(maxWidth: .infinity, maxHeight: .infinity).background(Color.blue) }\n';source.write_text(original)
    env=dict(os.environ,RUSTUP_TOOLCHAIN='stable',PATH=str(Path.home()/'.cargo/bin')+':'+os.environ['PATH'])
    log=(private/'server.log').open('wb');process=subprocess.Popen([sys.executable,str(ROOT/'canvas.py'),str(source),'--native-factory','makePreview','--platform','catalyst','--read-only','--width','390','--height','640','--port',str(a.port),'--work-dir',str(private/'work')],cwd=ROOT,env=env,stdout=log,stderr=log,start_new_session=True)
    base='http://127.0.0.1:'+str(a.port);result=dict(classification='actual CLI readonly native producer + HTTP guard + real owned file edits',phone_used=False,simulator_used=False,browser_tested=False);stage='startup'
    def state():
        if process.poll() is not None:raise RuntimeError('Owned server exited: '+(private/'server.log').read_text()[-2000:])
        bound=False
        for line in (private/'server.log').read_text().splitlines():
            try:entry=json.loads(line)
            except ValueError:continue
            if entry.get('url')==base and Path(entry.get('source','')).resolve()==source.resolve():bound=True
        if not bound:return None
        try:return json.load(urllib.request.urlopen(base+'/api/session',timeout=3))
        except OSError:return None
    def ready_after(generation):
        def read():
            value=state()
            if value and value['state']=='error' and value['generation']>generation:raise RuntimeError(value['error'])
            return value
        return wait(read,lambda v:v and v['state']=='ready' and v['generation']>generation)
    def pixels(value):
        frame=value['frame'];data=urllib.request.urlopen(base+'/artifact/'+frame['sha256'],timeout=3).read();assert sha(data)==frame['sha256']
        b=plistlib.loads(data)['bitmapDescription'];assert [b['width'],b['height']]==[780,1280]
        return sha(b['data'])
    try:
        first=ready_after(0);assert first['source_editable'] is False and first['source_sha256']==sha(original.encode());initial=pixels(first)
        stage='save-rejection';before=source.stat()
        request=urllib.request.Request(base+'/api/source',data=json.dumps(dict(source='Rejected browser edit',expected_sha256=first['source_sha256'])).encode(),headers={'Origin':base,'Content-Type':'application/json','X-Canvas-Token':first['token']})
        try:urllib.request.urlopen(request,timeout=3)
        except urllib.error.HTTPError as error:assert error.code==403 and 'read-only' in json.load(error)['error']
        else:raise AssertionError('Read-only source save accepted')
        assert source.read_text()==original and source.stat().st_mtime_ns==before.st_mtime_ns
        stage='external-edit';changed=original.replace('Before external edit','After external edit');source.write_text(changed);second=ready_after(first['generation']);changed_pixels=pixels(second)
        assert second['frame']['source_sha256']==sha(changed.encode()) and changed_pixels!=initial
        stage='compile-failure';source.write_text('DELIBERATE_READONLY_COMPILER_FAILURE')
        failed=wait(state,lambda v:v and v['state']=='error' and v['generation']>second['generation'])
        assert failed['frame']==second['frame'] and failed['revision']==second['revision']
        stage='restoration';source.write_text(original);restored=ready_after(failed['generation']);restored_pixels=pixels(restored);assert restored_pixels==initial
        result.update(state='passed',source_save_status=403,source_mtime_and_content_preserved_on_save=True,external_source_change_changed_native_pixels=True,compile_failure_retained_frame_revision=True,restored_full_native_pixels=True,initial_pixels=initial,changed_pixels=changed_pixels,restored_pixels=restored_pixels,generations=[first['generation'],second['generation'],failed['generation'],restored['generation']],target=restored['frame']['deployment_target'],sdk=restored['frame']['sdk_version'],native_extent=[780,1280],source_editable=restored['source_editable'])
    except Exception as error:result.update(state='failed',stage=stage,error_type=type(error).__name__,error=str(error).replace(str(private),'<owned-work>')[-2200:]);raise
    finally:
        if process.poll() is None:process.send_signal(signal.SIGINT)
        try:process.wait(timeout=12)
        except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=3);result['forced_server_group_stop']=True
        log.close();result['owned_server_exit_code']=process.returncode
        result['remaining_host_work_dirs']=len(list((private/'work').glob('catalyst-live-*')))
        if process.returncode!=0 or result['remaining_host_work_dirs']:
            result.update(state='failed',cleanup_error='Owned server/host cleanup did not satisfy the shutdown contract')
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    assert process.returncode==0 and result['remaining_host_work_dirs']==0;print(json.dumps(result))


if __name__=='__main__':main()
