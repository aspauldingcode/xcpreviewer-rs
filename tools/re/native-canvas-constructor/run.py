#!/usr/bin/env python3
"""Current shipped Canvas handle construction/weak-owner controls; no observers or UI."""
import argparse,fcntl,hashlib,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from portable_toolchain import run_tool
IMAGE=Path('/Applications/Xcode.app/Contents/SharedFrameworks/PreviewsFoundationHost.framework/Versions/A/PreviewsFoundationHost')
EXPECTED='80b34abeda06c019dcba8c7d89d0c6e10cd33092c549e9148df4027f4dcabb9c'
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path);a=parser.parse_args();a.output.mkdir(parents=True,exist_ok=False)
 report=dict(state='running',image_sha256=EXPECTED,controls=[],scope='Actual native handle construction/dynamic type/weak zeroing; not observer, callback, UI or full resource release')
 env={k:v for k,v in os.environ.items() if not k.startswith('DYLD_')}
 def run(args,budget,limit=65536):return run_tool(args,timeout=budget,limit=limit,env=env)
 try:
  with (ROOT/'research/state/controller.lock').open('a+') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);report['controller_lock_acquired']=True
   assert hashlib.sha256(IMAGE.read_bytes()).hexdigest()==EXPECTED,'Image changed; requalify'
   sdk=run(['/usr/bin/xcrun','--sdk','macosx','--show-sdk-version'],5).decode().strip();assert int(sdk.split('.')[0])>=27
   report.update(sdk_version=sdk,deployment_target='arm64-apple-macos27.0')
   objects=[]
   for name,source in [('bridge',HERE/'bridge.s'),('identity',ROOT/'tools/re/native-canvas-runtime/identity.c')]:
    obj=a.output/(name+'.o');run(['/usr/bin/xcrun','--sdk','macosx','clang','-target',report['deployment_target'],'-c',str(source),'-o',str(obj)],10);objects.append(str(obj))
   exe=a.output/'probe'
   run(['/usr/bin/xcrun','--sdk','macosx','swiftc','-target',report['deployment_target'],'-module-cache-path',str(a.output/'module-cache'),'-import-objc-header',str(HERE/'bridge.h'),str(HERE/'probe.swift'),*objects,'-Xlinker','-rpath','-Xlinker','/Applications/Xcode.app/Contents','-o',str(exe)],30,64*1024*1024)
   # Inner6s child + outer8s process-group budget, with existing2s cleanup bound.
   wrapper='import subprocess,json,sys; q=subprocess.run(sys.argv[1:],capture_output=True,text=True,timeout=6); print(json.dumps(dict(returncode=q.returncode,stdout=q.stdout,stderr=q.stderr)))'
   for mode,expected in [('normal',0),('wrong-uuid',65),('invalid-mode',66),('wrong-size',67)]:
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest()==EXPECTED
    began=time.monotonic();result=json.loads(run([sys.executable,'-c',wrapper,str(exe),mode],8));assert result['returncode']==expected
    (a.output/(mode+'.stdout')).write_text(result['stdout']);(a.output/(mode+'.stderr')).write_text(result['stderr'])
    rows=[json.loads(line) for line in result['stdout'].splitlines()]
    if mode=='normal':
     assert rows[-1]['event']=='pass' and rows[-1]['handle_constructor_calls']==10 and rows[-1]['weak_zero_controls']==10
     for index in range(10):
      created,dropped=rows[4+index*2:6+index*2];assert created==dict(event='native-owner-created',index=index,weak_present=True) and dropped==dict(event='native-owner-dropped',index=index,weak_zero=True)
    else:assert rows[-1]['event']=='guard-rejected' and rows[-1]['handle_constructor_calls']==0 and not any(r['event']=='native-owner-created' for r in rows)
    report['controls'].append(dict(mode=mode,returncode=result['returncode'],trace=rows,stderr_bytes=len(result['stderr'].encode()),owned_child_and_wrapper_waited=True,elapsed_ms=round((time.monotonic()-began)*1000)))
   report.update(state='passed',source_sha256={f:hashlib.sha256((HERE/f).read_bytes()).hexdigest() for f in ['probe.swift','bridge.s','bridge.h']})
 except Exception as error:report.update(state='failed',error=str(error),cleanup=getattr(error,'cleanup',{}));raise
 finally:(a.output/'result.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(state=report['state'],native_children=len(report['controls']),handle_constructions=10,weak_zero_observations=10)))
if __name__=='__main__':main()
