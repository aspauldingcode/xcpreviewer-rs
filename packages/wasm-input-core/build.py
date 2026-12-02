#!/usr/bin/env python3
"""Compile exact selected original Swift source to the declared bare WASM component ABI."""
import argparse,hashlib,json,os,shutil,stat,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from server import find_llvm
from portable_toolchain import run_tool
def tools(swiftc=None,clang=None,wasm_ld=None,node=None):
    c,l=find_llvm();c=clang or c;l=wasm_ld or l
    s=swiftc or (str(Path(c).parent/'swiftc') if c and Path(c).parent.joinpath('swiftc').is_file() else shutil.which('swiftc'))
    result=dict(swiftc=s,clang=c,wasm_ld=l,node=node or shutil.which('node'))
    for key,value in result.items():
        if not value or not Path(value).is_file() or not os.access(value,os.X_OK):raise ValueError('Missing executable '+key)
        result[key]=str(Path(value).absolute())
    return result
def read_source(path):
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):raise ValueError('Component source must remain a regular file')
        data=stream.read(65537)
    if not 0<len(data)<=65536:raise ValueError('Component source must contain1–65536 UTF8 bytes')
    data.decode('utf-8');return data
def build(source,selected,*,cancelled=None,view_library=False):
    if not 0<len(source)<=65536:raise ValueError('Component source must contain1–65536 UTF8 bytes')
    source.decode('utf-8')
    with tempfile.TemporaryDirectory(prefix='canvas-swift-source-') as name:
        work=Path(name);(work/'Input.swift').write_bytes(source);bins=work/'bin';bins.mkdir();marker=work/'native-command';shim=bins/'xcrun';shim.write_text('#!/bin/sh\nprintf invoked > "'+str(marker)+'"\nexit 97\n');shim.chmod(0o700)
        env=dict(os.environ,PATH=str(bins));env.pop('SDKROOT',None);env.pop('DEVELOPER_DIR',None)
        def run(args,timeout,limit=65536):return run_tool(args,timeout=timeout,limit=limit,env=env,cancelled=cancelled)
        version=run([selected['swiftc'],'--version'],30).decode().splitlines()[0]
        flags=['-target','wasm32-unknown-none-wasm','-enable-experimental-feature','Embedded','-wmo','-parse-as-library','-Osize','-module-cache-path',str(work/'cache'),'-I',str(HERE/'include'),'-emit-object']
        library_objects=[];library_receipt=None
        if view_library:
            library=read_source(ROOT/'packages/libreui/LibreUI.swift');(work/'LibreUI.swift').write_bytes(library)
            run([selected['swiftc'],*flags,'-module-name','LibreUI','-emit-module','-emit-module-path',str(work/'LibreUI.swiftmodule'),str(work/'LibreUI.swift'),'-o',str(work/'libreui.o')],30,64*1024*1024)
            flags+=['-I',str(work)];library_objects=[str(work/'libreui.o')]
            library_receipt=dict(name='LibreUI',source_sha256=hashlib.sha256(library).hexdigest(),scope='original integer-grid result-builder subset; not Apple SwiftUI')
        run([selected['swiftc'],*flags,str(work/'Input.swift'),'-o',str(work/'input.o')],30,64*1024*1024)
        run([selected['clang'],'--target=wasm32','-O2','-nostdlib','-fno-builtin','-c',str(HERE/'Pixels.c'),'-o',str(work/'pixels.o')],10)
        exports=['pixels','capacity','width','height','render','event','value','revision','sequence','pressed']
        run([selected['wasm_ld'],'--fatal-warnings','--no-entry','--export-memory','--export-if-defined=canvas_set_scheme','--export-if-defined=canvas_scheme','--initial-memory=131072','--max-memory=131072',*['--export=canvas_'+v for v in exports],str(work/'input.o'),str(work/'pixels.o'),*library_objects,'-o',str(work/'input.wasm')],10)
        data=(work/'input.wasm').read_bytes()
        if len(data)>1048576:raise ValueError('Component module exceeds1MiB')
        receipt=json.loads(run([selected['node'],str(HERE/'admit.mjs'),str(work/'input.wasm')],5))
        if receipt['state']!='passed' or receipt['module_sha256']!=hashlib.sha256(data).hexdigest() or marker.exists():raise ValueError('Component ABI/integrity/native admission failed')
        receipt.update(compiler_version=version,tools={k:dict(invocation=v,resolved_path=str(Path(v).resolve())) for k,v in selected.items()},source_sha256=hashlib.sha256(source).hexdigest(),apple_sdk_used=False,native_command_attempted=False,target='wasm32-unknown-none-wasm',swiftui_qualified=False)
        if library_receipt:receipt['view_library']=library_receipt
        return data,receipt
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--bundle-out',required=True,type=Path)
    p.add_argument('--view-library',action='store_true',help='Compile the original LibreUI integer-grid result-builder module')
    for key in ['swiftc','clang','wasm-ld','node']:p.add_argument('--'+key)
    a=p.parse_args()
    if a.bundle_out.exists():p.error('Bundle output must be a new directory')
    source=read_source(a.source.resolve(strict=True))
    data,receipt=build(source,tools(a.swiftc,a.clang,a.wasm_ld,a.node),view_library=a.view_library);a.bundle_out.mkdir(parents=True,exist_ok=False)
    (a.bundle_out/'input.wasm').write_bytes(data);(a.bundle_out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':main()
