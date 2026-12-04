#!/usr/bin/env python3
"""Pinned Xcode27.2 owned image/type qualification. No Canvas methods are invoked."""
import argparse,fcntl,hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from portable_toolchain import run_tool
IMAGE=Path('/Applications/Xcode.app/Contents/SharedFrameworks/PreviewsFoundationHost.framework/Versions/A/PreviewsFoundationHost')
EXPECTED='80b34abeda06c019dcba8c7d89d0c6e10cd33092c549e9148df4027f4dcabb9c'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
 report=dict(state='running',framework_sha256=EXPECTED,callback_behavior_verified=False,scope='Owned native loaded-image, symbol and type-metadata qualification only',controls=[])
 try:
  with (ROOT/'research/state/controller.lock').open('a+') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);report['controller_lock_acquired']=True
   assert hashlib.sha256(IMAGE.read_bytes()).hexdigest()==EXPECTED,'Current image differs; requalify before execution'
   sdk=run_tool(['/usr/bin/xcrun','--sdk','macosx','--show-sdk-version'],timeout=5).decode().strip();assert int(sdk.split('.')[0])>=27
   report.update(sdk_version=sdk,deployment_target='arm64-apple-macos27.0')
   obj=a.output/'identity.o';exe=a.output/'metadata'
   run_tool(['/usr/bin/xcrun','--sdk','macosx','clang','-target',report['deployment_target'],'-c',str(ROOT/'tools/re/native-canvas-runtime/identity.c'),'-o',str(obj)],timeout=10)
   run_tool(['/usr/bin/xcrun','--sdk','macosx','swiftc','-target',report['deployment_target'],'-module-cache-path',str(a.output/'module-cache'),'-import-objc-header',str(HERE/'identity.h'),str(HERE/'metadata.swift'),str(obj),'-Xlinker','-rpath','-Xlinker','/Applications/Xcode.app/Contents','-o',str(exe)],timeout=30,limit=64*1024*1024)
   assert hashlib.sha256(IMAGE.read_bytes()).hexdigest()==EXPECTED
   began=time.monotonic();normal=json.loads(run_tool([str(exe)],timeout=8));assert normal['state']=='passed'
   assert [(t['size'],t['stride']) for t in normal['types']]==[(8,8),(8,8),(24,24)]
   report['controls'].append(dict(mode='normal',result=normal,owned_root_waited=True,elapsed_ms=round((time.monotonic()-began)*1000)))
   # The outer bounded runner owns the process group; the wrapper waits the rejected child.
   wrapper='import subprocess,json,sys; q=subprocess.run(sys.argv[1:],capture_output=True,text=True,timeout=6); print(json.dumps(dict(returncode=q.returncode,stdout=q.stdout,stderr=q.stderr)))'
   began=time.monotonic();negative=json.loads(run_tool([sys.executable,'-c',wrapper,str(exe),'0'*32],timeout=8));rejected=json.loads(negative['stdout'])
   assert negative['returncode']==65 and rejected['state']=='rejected' and rejected['type_metadata_queried'] is False
   report['controls'].append(dict(mode='wrong-uuid',result=rejected,returncode=65,owned_child_and_wrapper_waited=True,elapsed_ms=round((time.monotonic()-began)*1000)))
   report.update(state='passed',source_sha256=hashlib.sha256((HERE/'metadata.swift').read_bytes()).hexdigest())
 except Exception as error:
  report.update(state='failed',error=str(error),cleanup=getattr(error,'cleanup',{}));raise
 finally:(a.output/'result.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report))
if __name__=='__main__':main()
