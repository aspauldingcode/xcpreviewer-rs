#!/usr/bin/env python3
"""Pinned actual Xcode27.2 observer/cancel/owner controls in owned macOS27 helpers."""
import argparse,fcntl,hashlib,json,os,sys,time
from pathlib import Path
from verify import verify,EXPECTED
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'packages/canvas-dev'));from portable_toolchain import run_tool
IMAGE=Path('/Applications/Xcode.app/Contents/SharedFrameworks/PreviewsFoundationHost.framework/Versions/A/PreviewsFoundationHost')
SHA='80b34abeda06c019dcba8c7d89d0c6e10cd33092c549e9148df4027f4dcabb9c'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
 report=dict(state='running', source_sha256={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in ['probe.swift','bridge.s','bridge.h','verify.py','run.py','README.md']},image_sha256=SHA,controls=[],scope='Actual native observer/cancel/invalidation/owned-context FD controls; not full Canvas rendering/input or resource reclamation')
 env={k:v for k,v in os.environ.items() if not k.startswith('DYLD_')}
 def run(args,budget,limit=65536):return run_tool(args,timeout=budget,limit=limit,env=env)
 try:
  with (ROOT/'research/state/controller.lock').open('a+') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);report['controller_lock_acquired']=True
   assert hashlib.sha256(IMAGE.read_bytes()).hexdigest()==SHA
   sdk=run(['/usr/bin/xcrun','--sdk','macosx','--show-sdk-version'],5).decode().strip();assert int(sdk.split('.')[0])>=27
   report.update(sdk_version=sdk,deployment_target='arm64-apple-macos27.0')
   objects=[]
   for label,source in [('bridge',HERE/'bridge.s'),('identity',ROOT/'tools/re/native-canvas-runtime/identity.c')]:
    obj=a.output/(label+'.o');run(['/usr/bin/xcrun','--sdk','macosx','clang','-target',report['deployment_target'],'-c',str(source),'-o',str(obj)],10);objects.append(str(obj))
   exe=a.output/'probe'
   run(['/usr/bin/xcrun','--sdk','macosx','swiftc','-target',report['deployment_target'],'-module-cache-path',str(a.output/'module-cache'),'-import-objc-header',str(HERE/'bridge.h'),str(HERE/'probe.swift'),*objects,'-Xlinker','-rpath','-Xlinker','/Applications/Xcode.app/Contents','-o',str(exe)],30,64*1024*1024)
   wrapper='import subprocess,json,sys; q=subprocess.run(sys.argv[1:],capture_output=True,text=True,timeout=6); print(json.dumps(dict(returncode=q.returncode,stdout=q.stdout,stderr=q.stderr)))'
   for mode in EXPECTED:
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest()==SHA
    began=time.monotonic();r=json.loads(run([sys.executable,'-c',wrapper,str(exe),mode],8))
    (a.output/(mode+'.stdout')).write_text(r['stdout']);(a.output/(mode+'.stderr')).write_text(r['stderr'])
    item=dict(mode=mode,returncode=r['returncode'],stderr_bytes=len(r['stderr'].encode()),elapsed_ms=round((time.monotonic()-began)*1000),owned_child_and_wrapper_waited=True);report['controls'].append(item)
    assert r['returncode']==(65 if mode=="wrong-uuid" else 0),(mode,r['returncode'],r['stderr'])
    item['trace']=[json.loads(line) for line in r['stdout'].splitlines()];item['assertions']=verify(item['trace'],mode)
   report.update(state='passed',source_sha256={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in ['probe.swift','bridge.s','bridge.h','verify.py']})
 except Exception as e:report.update(state='failed',error=str(e),cleanup=getattr(e,'cleanup',{}));raise
 finally:(a.output/'result.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(state=report['state'],native_children=len(report['controls']),callbacks=sum(x['assertions']['callbacks'] for x in report['controls']),probe_fds_closed=sum(x['assertions']['probe_fds_closed'] for x in report['controls']))))
if __name__=='__main__':main()
