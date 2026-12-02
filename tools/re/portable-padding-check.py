#!/usr/bin/env python3
"""Execute uniform padding in import-free WASM; optional frozen native hashes are data only."""
import argparse,hashlib,json,os,platform,shutil,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'));sys.path.insert(0,str(ROOT/'tools/re'))
from server import find_llvm
from reloop.sourceframe import render
from reloop.primarysource import expression


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--require-linux',action='store_true')
    parser.add_argument('--clang');parser.add_argument('--wasm-ld');parser.add_argument('--node');parser.add_argument('--oracle',type=Path);args=parser.parse_args()
    if args.require_linux and platform.system()!='Linux':raise ValueError('Actual Linux host required')
    clang,ld=find_llvm();clang=args.clang or clang;ld=args.wasm_ld or ld;node=args.node or shutil.which('node')
    clang,ld,node=[Path(v).absolute() for v in [clang,ld,node]]
    receipt=dict(classification='actual LLVM/Node WASM uniform padding execution',host_system=platform.system(),native_runtime_used=False,phone_used=False,simulator_used=False,rows=[])
    oracle=json.loads(args.oracle.read_text()) if args.oracle else None
    with tempfile.TemporaryDirectory(prefix='canvas-padding-wasm-') as directory:
        root=Path(directory).resolve();sentinel=root/'xcrun';marker=root/'native-invoked';sentinel.write_text('#!/bin/sh\nprintf invoked > "'+str(marker)+'"\nexit 97\n');sentinel.chmod(0o700)
        os.environ['PATH']=str(root);os.environ.pop('SDKROOT',None);os.environ.pop('DEVELOPER_DIR',None)
        try:
            for index,(padding,width,height,opaque,reverse) in enumerate([(0,17,9,True,0),(1,17,9,True,0),(3,17,9,True,0),(8,17,9,True,0),(31,2,2,True,0),(3,7,5,False,1)]):
                source=expression(4 if opaque else 8,reverse,width,height)
                if opaque:source=source.replace('opacity: 0.5','opacity: 1.0').replace('opacity: 0.25','opacity: 1.0')
                source+='.padding('+str(padding)+')'
                stride=None if opaque else (width+2*padding)*4+12
                output=root/str(index);result=render(source,root/'cache',output,clang,ld,node,stride=stride)
                folder=output/'versions'/result['entry_sha256'];data=(folder/'allocation.raw').read_bytes();config=result['config'];runtime=json.loads((folder/'runtime.json').read_text())
                assert runtime['imports']==0 and runtime['memory_bytes']==131072 and runtime['invalid_unchanged'] is True
                row=dict(padding=padding,config=config,stride=result['stride'],module_sha256=result['module_sha256'],allocation_sha256=hashlib.sha256(data).hexdigest(),image_sha256=hashlib.sha256(data[:result['stride']*config['height']]).hexdigest(),imports=runtime['imports'],invalid_requests=runtime['invalid_requests'],invalid_unchanged=runtime['invalid_unchanged'])
                if oracle and opaque and padding in [0,1,3,8]:
                    matches=[r for r in oracle['rows'] if r['padding']==padding]
                    assert len(matches)==2 and all(r['sha256']==row['image_sha256'] for r in matches)
                    row['frozen_native_light_dark_exact']=True
                receipt['rows'].append(row)
            assert not marker.exists();receipt.update(state='passed',xcrun_attempted=False,full_allocation_bytes=16384,windows_tested=False,browser_tested=False)
        except Exception as error:receipt.update(state='failed',error_type=type(error).__name__,error=str(error).replace(str(root),'<owned-work>')[-1800:]);raise
        finally:
            args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))

if __name__=='__main__':main()
