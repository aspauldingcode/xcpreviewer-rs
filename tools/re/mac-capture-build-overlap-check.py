#!/usr/bin/env python3
"""Owned public AppKit capture/file-watch overlap with an explicit test barrier."""
from pathlib import Path
from contextlib import contextmanager
import argparse,hashlib,json,sys,tempfile,threading,time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
import server

def wait_for(predicate,seconds=45):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        value=predicate()
        if value:return value
        time.sleep(.025)
    raise RuntimeError('Owned overlap check exceeded its deadline')

@contextmanager
def private_workspace(parent):
    # Retain the owned fixture/workspace privately, including on failure.
    yield tempfile.mkdtemp(prefix='mac-capture-overlap-',dir=parent)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.parent.mkdir(parents=True,exist_ok=True)
    result={'classification':'actual owned public AppKit capture and real source-file rebuild; controlled scheduling barrier','passed':False}
    real_controller=server.native_controller
    held=threading.Event();release=threading.Event();build_waiting=threading.Event();waits=[];capture_errors=[]
    cancel_probe=threading.Event();cancel_waiting=threading.Event();unlock=threading.Event();owner=None
    @contextmanager
    def observed_controller(wait_seconds=0,**options):
        start=time.monotonic();overlap=wait_seconds==9 and held.is_set()
        if overlap:build_waiting.set()
        if wait_seconds==9 and cancel_probe.is_set():cancel_waiting.set()
        with real_controller(wait_seconds=wait_seconds,**options):
            if overlap:waits.append(time.monotonic()-start)
            yield
    session=None;thread=None
    try:
        server.native_controller=observed_controller
        with private_workspace(args.output.parent) as temp:
            folder=Path(temp);source=folder/'Fixture.swift'
            original=(ROOT/'examples/canvas-demos/MacTimer.swift').read_text()
            before_text=original.replace('Capture current to see the latest tick.','Before overlap')
            after_text=before_text.replace('Before overlap','After overlap')
            source.write_text(before_text)
            session=server.Session(source,folder/'work',factory='makePreview',interactive=True)
            session.start()
            def ready():
                value=session.snapshot()
                if value['state']=='error':raise RuntimeError(value['error'])
                return value if value['state']=='ready' else None
            before=wait_for(ready);old_host=session.host;request=old_host.request
            def delayed_capture(action,**values):
                if action=='capture':
                    held.set()
                    if not release.wait(3):raise RuntimeError('Controlled capture release deadline')
                return request(action,**values)
            old_host.request=delayed_capture
            def capture():
                try:session.capture_current(dict(live_host_id=old_host.identity,expected_frame_sha256=before['frame']['sha256']))
                except Exception as error:capture_errors.append((type(error).__name__,str(error)))
            thread=threading.Thread(target=capture);thread.start()
            if not held.wait(2):raise RuntimeError('Capture did not acquire controller')
            source.write_text(after_text)
            if not build_waiting.wait(2):raise RuntimeError('Real source build did not reach controller')
            during=session.snapshot()
            assert during['state']=='building' and during['revision']==before['revision'] and during['frame']==before['frame']
            time.sleep(.1);release.set();thread.join(10)
            assert not thread.is_alive() and capture_errors and capture_errors[0][0]=='FileExistsError'
            after=wait_for(ready)
            assert after['generation']==before['generation']+1 and after['revision']==before['revision']+1
            assert after['frame']['source_sha256']==hashlib.sha256(after_text.encode()).hexdigest()
            assert session.host is not old_host and waits and waits[0]>=.05
            wait_for(lambda:old_host.closed and old_host.process.poll() is not None,5)
            assert old_host.process.returncode==0
            result.update(source_changed_on_owned_copy=True,last_frame_retained_while_build_waited=True,
                superseded_capture_discarded=True,new_source_frame_admitted=True,old_owned_host_closed=True,
                generation_delta=1,revision_delta=1,controller_wait_seconds=round(waits[0],3),
                capture_error=capture_errors[0][0],target=after['frame']['deployment_target'],sdk=after['frame']['sdk_version'],
                scale=after['frame']['scale'],scope='No browser, iOS or private Canvas protocol exercised; user source/processes untouched')
            replacement=session.host;watcher=session.thread;occupied=threading.Event();owner_errors=[]
            def own_controller():
                try:
                    with real_controller():occupied.set();unlock.wait(3)
                except Exception as error:owner_errors.append(error);occupied.set()
            owner=threading.Thread(target=own_controller);owner.start()
            assert occupied.wait(1) and not owner_errors
            cancel_probe.set();source.write_text(after_text.replace('After overlap','Cancelled queued build'))
            assert cancel_waiting.wait(2)
            start=time.monotonic();session.close();close_ms=round((time.monotonic()-start)*1000);session=None
            assert replacement.closed and replacement.process.poll()==0 and not watcher.is_alive()
            assert close_ms<1000 and owner.is_alive() and not unlock.is_set()
            unlock.set();owner.join(2);assert not owner.is_alive()
            result.update(passed=True,replacement_owned_host_closed=True,watcher_joined=True,
                queued_build_cancelled_on_close=True,close_ms=close_ms,controller_owner_retained_on_close=True)
    except Exception as error:
        result['failure']=type(error).__name__+': '+str(error)
        raise
    finally:
        release.set()
        unlock.set()
        if owner:owner.join(2)
        if thread:thread.join(10)
        if session:session.close()
        server.native_controller=real_controller
        args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':main()
