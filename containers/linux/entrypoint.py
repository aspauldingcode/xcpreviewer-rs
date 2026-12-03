#!/usr/bin/env python3
"""Linux-only project image entrypoint; no host SDK, socket or source bind required."""
import argparse,hashlib,json,os,platform,shutil,subprocess,sys,time
from pathlib import Path
ROOT=Path('/opt/libre-canvas');sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from portable_toolchain import run_tool

def identity():
 if platform.system()!='Linux' or os.geteuid()==0:raise RuntimeError('Non-root Linux guest required')
 forbidden=['/Applications/Xcode.app','/System/Library/Frameworks','/Library/Developer','/var/run/docker.sock','/run/host-services/ssh-auth.sock']
 assert not any(Path(x).exists() for x in forbidden)
 assert not shutil.which('xcrun') and not shutil.which('xcodebuild') and not (ROOT/'.git').exists()
 manifest=json.loads((ROOT/'source-manifest.json').read_text())
 for name,digest in manifest['files'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
 versions={}
 for name in ['swiftc','node','clang','wasm-ld']:
  executable=shutil.which(name) if name in ['swiftc','node'] else str(Path(os.environ['LLVM_BIN'])/name)
  began=time.monotonic();versions[name]=dict(path=executable,version=run_tool([executable,'--version'],timeout=30).decode().splitlines()[0],elapsed_ms=round((time.monotonic()-began)*1000))
 return dict(system=platform.system(),machine=platform.machine(),kernel=platform.release(),uid=os.geteuid(),os_release=Path('/etc/os-release').read_text(),tools=versions,forbidden_paths_absent=forbidden,apple_commands_absent=True,source_manifest_verified=True,source_commit_at_snapshot=manifest['source_commit_at_snapshot'],snapshot_dirty=manifest['working_tree_dirty'],declared_host_bind_mounts_required=False,scope='Actual guest/toolchain and allowlisted source identity; not full SwiftUI or universal sandbox proof')

def check():
 report=dict(state='running',identity=identity(),checks=[]);work=Path('/work/check');work.mkdir(exist_ok=False);deadline=time.monotonic()+720
 commands=[('embedded-input',[sys.executable,'packages/wasm-input-core/check.py','--require-linux','--output',str(work/'embedded-input.json')]),('source-watch',[sys.executable,'tools/re/swift-component-source-check.py','--require-linux','--output',str(work/'source-watch.json')]),('counter',[sys.executable,'tools/re/wasm-counter-check.py','--require-linux','--output',str(work/'counter.json')])]
 commands.append(('pointer-map',[sys.executable,'tools/re/wasm-pointer-map-check.py','--require-linux','--output',str(work/'pointer-map.json')]))
 for fixture in ['composition','optional','opacity','rounded','measurement','hstack','vstack','environment','semantic']:
  commands.append((fixture,[sys.executable,'tools/re/wasm-composition-check.py','--fixture',fixture,'--require-linux','--output',str(work/(fixture+'.json'))]))
 try:
  for name,args in commands:
   began=time.monotonic();remaining=deadline-began
   if remaining<=0:raise TimeoutError('Guest qualification720s deadline')
   result=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,timeout=min(180,remaining));path=work/(name+'.json')
   item=dict(name=name,returncode=result.returncode,elapsed_ms=round((time.monotonic()-began)*1000),stdout=result.stdout[-2000:],stderr=result.stderr[-4000:])
   if path.exists():item['result']=json.loads(path.read_text())
   report['checks'].append(item)
   if result.returncode:raise RuntimeError('Guest check failed: '+name)
  report['state']='passed'
 except Exception as error:report.update(state='failed',error=str(error));raise
 finally:
  (work/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print('LIBRE_CANVAS_RESULT='+json.dumps(report),flush=True)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['identity','check','serve'],nargs='?',default='serve');p.add_argument('--port',type=int,default=59170);a=p.parse_args()
 if a.mode=='identity':print(json.dumps(identity(),indent=2));return
 if a.mode=='check':check();return
 record=identity();print('LIBRE_CANVAS_GUEST='+json.dumps(record),flush=True)
 source=Path('/work/Environment.swift')
 if not source.exists():shutil.copyfile(ROOT/'examples/wasm-environment/Environment.swift',source)
 work=Path('/work')/('session-'+str(time.time_ns()))
 os.execv(sys.executable,[sys.executable,str(ROOT/'component.py'),str(source),'--view-library','--listen','0.0.0.0','--work-dir',str(work),'--port',str(a.port)])
if __name__=='__main__':main()
