#!/usr/bin/env python3
"""Compile and execute the original WASM counter with independent full-pixel/control assertions."""
import argparse,json,os,platform,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from component_session import compiler
from portable_toolchain import run_tool
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--require-linux',action='store_true')
    for key in ['swiftc','clang','wasm-ld','node']:p.add_argument('--'+key)
    a=p.parse_args()
    if a.require_linux and platform.system()!='Linux':raise ValueError('Actual Linux host required')
    report=dict(host_system=platform.system(),swiftui_qualified=False,browser_tested=False)
    try:
        selected=compiler.tools(a.swiftc,a.clang,a.wasm_ld,a.node);data,receipt=compiler.build((ROOT/'examples/wasm-counter/Counter.swift').read_bytes(),selected)
        with tempfile.TemporaryDirectory(prefix='wasm-counter-check-') as name:
            module=Path(name)/'counter.wasm';module.write_bytes(data);env=dict(os.environ,PATH='/nonexistent');env.pop('SDKROOT',None);env.pop('DEVELOPER_DIR',None)
            execution=json.loads(run_tool([selected['node'],str(ROOT/'examples/wasm-counter/check.mjs'),str(module)],timeout=10,limit=1024*1024,env=env))
            if execution['state']!='passed' or execution['module_sha256']!=receipt['module_sha256']:raise ValueError('Counter execution identity failed')
        report.update(state='passed',build=receipt,execution=execution)
    except Exception as error:report.update(state='failed',error=str(error));raise
    finally:
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(state=report['state'],frames=len(execution['frames']),packets=len(execution['trace']))))
if __name__=='__main__':main()
