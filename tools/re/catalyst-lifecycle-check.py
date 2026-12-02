#!/usr/bin/env python3
"""Real owned Catalyst source/config replacement and compiler-failure controls.

No browser, phone, Simulator, private Canvas protocol or forced-startup-hang claim.
"""
import argparse,hashlib,json,os,platform,plistlib,subprocess,sys,tempfile,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from server import Session,native_controller


def sha(data):return hashlib.sha256(data).hexdigest()


def wait(read,predicate,seconds=65):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        value=read()
        if predicate(value):return value
        time.sleep(.1)
    raise TimeoutError('Lifecycle observable-state deadline')


def command(pid):
    return subprocess.run(['/bin/ps','-p',str(pid),'-o','comm='],capture_output=True,text=True,timeout=2).stdout.strip()


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    assert platform.system()=='Darwin'
    fixture=ROOT/'examples/canvas-demos/IOSTasks.swift';original=fixture.read_bytes();fixture_hash=sha(original)
    private=Path(tempfile.mkdtemp(prefix='catalyst-lifecycle-'));source=private/'Tasks.swift';source.write_bytes(original)
    session=Session(source,private/'work',factory='makePreview',interactive=True,platform='catalyst',width=390,height=844,debounce=.1)
    session.configure(dict(appearance='light',color_scheme='light',scale=2))
    hosts=[];trace=[];result=dict(classification='actual local public Catalyst source/config lifecycle and native compiler failure',phone_used=False,simulator_used=False,browser_tested=False,forced_startup_hang_tested=False)
    def observe(name):
        value=session.snapshot();host=session.host;assert host and host.native_pid
        assert command(host.native_pid)==str(host.executable),'Owned native identity mismatch'
        bitmap=plistlib.loads(session.blobs[value['frame']['sha256']])['bitmapDescription']
        assert [bitmap['width'],bitmap['height']]==[390*value['config']['scale'],844*value['config']['scale']]
        hosts.append(host);trace.append(dict(stage=name,generation=value['generation'],revision=value['revision'],host_identity=host.identity,source_sha256=value['frame']['source_sha256'],pixels_sha256=sha(bitmap['data']),extent=[bitmap['width'],bitmap['height']],scheme=value['frame']['color_scheme'],target=value['frame']['deployment_target'],sdk=value['frame']['sdk_version']))
        return value,host
    def ready_after(generation):
        def read():
            value=session.snapshot()
            if value['generation']>generation and value['state']=='error':raise RuntimeError(value['error'])
            return value
        return wait(read,lambda v:v['state']=='ready' and v['generation']>generation)
    def retired(host):
        wait(lambda:host.closed and host.process.poll() is not None and not host.work.exists(),bool,8)
        assert host.process.returncode==0,'Owned LaunchServices helper did not exit normally'
        assert command(host.native_pid)!=str(host.executable),'Old owned native process remains'
        assert host.process.stdin.closed and host.process.stdout.closed and host.stderr.closed
        return dict(normal_helper_exit=host.process.returncode,owned_native_executable_absent=True,work_and_fifos_removed=True,streams_closed=True)
    try:
        session.start();ready_after(0);first,old=observe('initial-light2x')
        source.write_bytes(original+b'\nTHIS_IS_A_DELIBERATE_COMPILER_FAILURE\n')
        failed=wait(session.snapshot,lambda v:v['state']=='error' and v['generation']>first['generation'])
        assert failed['frame']==first['frame'] and failed['revision']==first['revision'] and session.host is old
        assert command(old.native_pid)==str(old.executable) and old.work.exists()
        try:session.input(dict(live_host_id=old.identity,x=100,y=355))
        except FileExistsError:pass
        else:raise AssertionError('Input accepted during compiler failure')
        trace.append(dict(stage='compiler-failure',frame_and_revision_retained=True,old_host_retained=True,input_rejected=True,generation=failed['generation'],error_contains_compiler_marker='THIS_IS_A_DELIBERATE_COMPILER_FAILURE' in failed['error']))
        assert trace[-1]['error_contains_compiler_marker']
        changed=original.replace(b'Make room for focus',b'Lifecycle replacement');assert changed!=original
        source.write_bytes(changed);ready_after(failed['generation']);second,new=observe('source-replacement')
        assert new.identity!=old.identity and second['frame']['source_sha256']==sha(changed)
        assert trace[-1]['pixels_sha256']!=trace[0]['pixels_sha256']
        trace[-1]['previous_host_cleanup']=retired(old)
        session.configure(dict(appearance='dark',color_scheme='dark',scale=1));ready_after(second['generation']);third,last=observe('config-dark1x')
        assert last.identity!=new.identity and third['frame']['color_scheme']=='dark' and third['frame']['scale']==1
        trace[-1]['previous_host_cleanup']=retired(new)
        result.update(state='passed',trace=trace,original_fixture_unchanged=sha(fixture.read_bytes())==fixture_hash)
        assert result['original_fixture_unchanged']
    except Exception as error:
        result.update(state='failed',trace=trace,error_type=type(error).__name__,error=str(error).replace(str(private),'<owned-work>')[-2500:]);raise
    finally:
        cleanup_errors=[];result['final_host_cleanup']=[]
        try:session.close()
        except Exception as error:cleanup_errors.append(type(error).__name__+': '+str(error))
        result['watcher_joined']=session.thread is None or not session.thread.is_alive()
        if not result['watcher_joined']:cleanup_errors.append('Watcher did not join')
        for host in hosts:
            try:result['final_host_cleanup'].append(retired(host))
            except Exception as error:cleanup_errors.append(type(error).__name__+': '+str(error))
        try:
            with native_controller():result['controller_reacquired']=True
        except Exception as error:cleanup_errors.append(type(error).__name__+': '+str(error))
        if cleanup_errors:result.update(state='failed',cleanup_errors=[error.replace(str(private),'<owned-work>') for error in cleanup_errors])
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
    assert result['state']=='passed',result.get('cleanup_errors');print(json.dumps(result))


if __name__=='__main__':main()
