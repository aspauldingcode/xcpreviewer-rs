#!/usr/bin/env python3
"""Controlled owned Mac host exit/recovery. Never target Xcode or Simulator."""
from pathlib import Path
import argparse,fcntl,json,os,signal,subprocess,time,urllib.request

ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--port',type=int,required=True);p.add_argument('--parent-pid',type=int,required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args();base=f'http://127.0.0.1:{a.port}'
def session():
    with urllib.request.urlopen(base+'/api/session',timeout=3) as r:return json.load(r)
def refresh(token):
    req=urllib.request.Request(base+'/api/refresh',data=b'{}',headers={'Origin':base,'Content-Type':'application/json','X-Canvas-Token':token})
    with urllib.request.urlopen(req,timeout=3) as r:assert r.status==200
before=session()
assert before['state']=='ready' and before['frame']['producer']=='AppKit.NSHostingView'
rows=[line.strip().split(None,2) for line in subprocess.check_output(['ps','-axo','pid=,ppid=,args='],text=True).splitlines()]
parent=next(r for r in rows if len(r)==3 and r[0]==str(a.parent_pid) and str(ROOT/'canvas.py') in r[2] and f'--port {a.port} ' in r[2]+' ')
child=next(r for r in rows if len(r)==3 and r[1]==parent[0] and r[2].split()[0].endswith('/live-host'))
pid=int(child[0]);assert os.getpgid(pid)==pid
terminated=False
try:
    with (ROOT/'research/state/controller.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        os.kill(pid,signal.SIGTERM);terminated=True
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            failed=session()
            if failed['state']=='error':break
            time.sleep(.05)
        assert failed['state']=='error' and 'exited (code -15)' in failed['error']
        assert failed['frame']==before['frame'] and failed['revision']==before['revision']
finally:
    if terminated:refresh(before['token'])
deadline=time.monotonic()+45
while time.monotonic()<deadline:
    recovered=session()
    if recovered['state']=='ready' and recovered['frame']['live_host_id']!=before['frame']['live_host_id']:break
    # Refresh admission is asynchronous; the prior error may remain until the watcher starts.
    if recovered['generation']>before['generation'] and recovered['state']=='error':raise RuntimeError(recovered['error'])
    time.sleep(.2)
assert recovered['state']=='ready' and recovered['frame']['live_host_id']!=before['frame']['live_host_id']
out={'classification':'actual owned public AppKit host termination -> API error retaining frame -> explicit rebuild -> new native host ready','exit_code':-15,'last_frame_and_revision_retained':True,'new_host_identity_after_refresh':True,'source_sha_unchanged':before['source_sha256']==recovered['source_sha256'],'target':recovered['frame']['deployment_target'],'sdk':recovered['frame']['sdk_version'],'scope':'controlled SIGTERM, not natural one-hour expiry or full resource settlement'}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
