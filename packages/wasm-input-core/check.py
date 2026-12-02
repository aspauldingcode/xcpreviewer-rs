#!/usr/bin/env python3
"""Build and execute original Embedded Swift input core with no Apple SDK or host imports."""
import argparse,hashlib,json,os,platform,shutil,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from server import find_llvm
from portable_toolchain import run_tool,ToolFailure

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path);parser.add_argument('--bundle-out',type=Path,help='Create a new owned directory containing the verified original module and receipt');parser.add_argument('--swiftc');parser.add_argument('--clang');parser.add_argument('--wasm-ld');parser.add_argument('--node');parser.add_argument('--require-linux',action='store_true');args=parser.parse_args()
    if args.require_linux and platform.system()!='Linux':raise ValueError('Actual Linux host required')
    clang,ld=find_llvm();clang=args.clang or clang;ld=args.wasm_ld or ld
    swift=args.swiftc or (str(Path(clang).parent/'swiftc') if Path(clang).parent.joinpath('swiftc').is_file() else shutil.which('swiftc'));node=args.node or shutil.which('node')
    report=dict(classification='actual Swift compiler to bare WASM original input/state component',host_system=platform.system(),apple_target=None,apple_sdk_used=False,swiftui_qualified=False,stage='tools')
    try:
        if args.bundle_out and args.bundle_out.exists():
            report['stage']='bundle-admission';raise ValueError('Bundle directory must be new; existing output preserved')
        if not all(v and Path(v).is_file() for v in [swift,clang,ld,node]):raise ValueError('Explicit Embedded Swift compiler, LLVM and Node required')
        report['tools']={k:dict(invocation=str(Path(v).absolute()),resolved_path=str(Path(v).resolve())) for k,v in [('swiftc',swift),('clang',clang),('wasm_ld',ld),('node',node)]}
        report['stage']='compiler-identity';started=time.monotonic()
        report['compiler_version']=run_tool([swift,'--version'],timeout=30).decode().splitlines()[0]
        report['compiler_identity_seconds']=round(time.monotonic()-started,3)
        with tempfile.TemporaryDirectory(prefix='canvas-embedded-swift-') as name:
            work=Path(name).resolve();bins=work/'bin';bins.mkdir();marker=work/'native-command';sentinel=bins/'xcrun';sentinel.write_text('#!/bin/sh\nprintf invoked > "'+str(marker)+'"\nexit 97\n');sentinel.chmod(0o700)
            os.environ['PATH']=str(bins);os.environ.pop('SDKROOT',None);os.environ.pop('DEVELOPER_DIR',None)
            flags=['-target','wasm32-unknown-none-wasm','-enable-experimental-feature','Embedded','-wmo','-parse-as-library','-Osize','-module-cache-path',str(work/'module-cache'),'-I',str(HERE/'include'),'-emit-object']
            report['stage']='compile';run_tool([swift,*flags,str(HERE/'Input.swift'),'-o',str(work/'input.o')],timeout=30,limit=64*1024*1024)
            run_tool([clang,'--target=wasm32','-O2','-nostdlib','-fno-builtin','-c',str(HERE/'Pixels.c'),'-o',str(work/'pixels.o')],timeout=10)
            exports=['pixels','capacity','width','height','render','event','value','revision','sequence','pressed']
            link=['--fatal-warnings','--no-entry','--export-memory','--initial-memory=131072','--max-memory=131072',*['--export=canvas_'+n for n in exports]]
            report['stage']='link';run_tool([ld,*link,str(work/'input.o'),str(work/'pixels.o'),'-o',str(work/'input.wasm')],timeout=10)
            report['stage']='execute';result=json.loads(run_tool([node,str(HERE/'check.mjs'),str(work/'input.wasm')],timeout=10))
            assert result['state']=='passed' and result['imports']==0 and not marker.exists()
            report['stage']='bad-bridge-control'
            bad=work/'BadBridge.swift';bad.write_text((HERE/'Input.swift').read_text().replace('import CanvasPixels','@_silgen_name("canvas_pixels") private func badPixels(_ extra: UInt64) -> UnsafeMutablePointer<UInt8>').replace('canvas_pixels()!','badPixels(0)'))
            run_tool([swift,*flags,str(bad),'-o',str(work/'bad.o')],timeout=30,limit=64*1024*1024)
            try:run_tool([ld,*link,str(work/'bad.o'),str(work/'pixels.o'),'-o',str(work/'bad.wasm')],timeout=10)
            except ToolFailure as error:
                if 'signature mismatch' not in str(error):raise
                report['bad_bridge_control']=dict(link_rejected=True,diagnostic=str(error).replace(str(work),'<owned-work>')[-1400:],wasm_executed=False)
            else:raise ValueError('Bad C interop was admitted')

            assert not marker.exists() and result['module_sha256']==hashlib.sha256((work/'input.wasm').read_bytes()).hexdigest()
            report.update(state='passed',stage='complete',target='wasm32-unknown-none-wasm',source_sha256=hashlib.sha256((HERE/'Input.swift').read_bytes()).hexdigest(),module_sha256=hashlib.sha256((work/'input.wasm').read_bytes()).hexdigest(),execution=result,native_command_attempted=False)
            if args.bundle_out:
                args.bundle_out.mkdir(parents=True,exist_ok=False)
                data=(work/'input.wasm').read_bytes()
                (args.bundle_out/'input.wasm').write_bytes(data)
                (args.bundle_out/'manifest.json').write_text(json.dumps(dict(schema=1,component='original-swift-input',module='input.wasm',sha256=report['module_sha256'],source_sha256=report['source_sha256'],imports=0,width=48,height=40,swiftui=False),indent=2)+'\n')
    except Exception as error:
        report.update(state='failed',error_type=type(error).__name__,error=str(error)[-2400:])
        if isinstance(error,ToolFailure):report['cleanup']=error.cleanup
        raise
    finally:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':main()
