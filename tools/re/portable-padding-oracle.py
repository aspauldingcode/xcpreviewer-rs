#!/usr/bin/env python3
"""Explicit optional macOS27+ ImageRenderer oracle; never used by portable previews."""
import argparse,hashlib,json,platform,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from server import native_controller
from portable_toolchain import run_tool


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path);args=parser.parse_args()
    receipt=dict(classification='public SwiftUI ImageRenderer intrinsic padding oracle',reference_only=True,apple_sdk_dependency=True,actual_wasm_execution=False,fixture_constructs_native_window=False)
    try:
        with native_controller(),tempfile.TemporaryDirectory(prefix='canvas-padding-oracle-') as name:
            root=Path(name).resolve();source=ROOT/'tools/re/fixtures/PortablePaddingOracle.swift';exe=root/'owned-padding-oracle'
            host=run_tool(['/usr/bin/sw_vers','-productVersion']).decode().strip();sdk=run_tool(['/usr/bin/xcrun','--sdk','macosx','--show-sdk-version']).decode().strip()
            if min(int(host.split('.')[0]),int(sdk.split('.')[0]))<27:raise ValueError('Host and Apple SDK27+ required')
            sdkpath=run_tool(['/usr/bin/xcrun','--sdk','macosx','--show-sdk-path']).decode().strip();target=platform.machine()+'-apple-macos27.0'
            receipt.update(stage='compile',host_version=host,sdk_version=sdk,deployment_target=target,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
            run_tool(['/usr/bin/xcrun','swiftc','-parse-as-library','-swift-version','6','-module-cache-path',str(root/'module-cache'),'-target',target,'-sdk',sdkpath,str(source),'-o',str(exe)],timeout=60,limit=64*1024*1024)
            identity=hashlib.sha256(exe.read_bytes()).hexdigest();receipt['stage']='render'
            rows=json.loads(run_tool([str(exe),str(root)],timeout=10,limit=64*1024*1024));assert identity==hashlib.sha256(exe.read_bytes()).hexdigest()
            for row in rows:
                p=row['padding'];w,h=17+2*p,9+2*p;data=(root/row.pop('file')).read_bytes()
                expected=b''.join(bytes([0,255,0,255]) if p<=x<w-p and p<=y<h-p else bytes(4) for y in range(h) for x in range(w))
                assert (row['width'],row['height'])==(w,h) and data==expected
                row.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),exact_expected=True)
            receipt.update(state='passed',stage='complete',rows=rows)
    except Exception as error:receipt.update(state='failed',error_type=type(error).__name__,error=str(error)[-1600:]);raise
    finally:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))

if __name__=='__main__':main()
