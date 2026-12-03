#!/usr/bin/env python3
"""Compile original input and exercise real UI transport mapping in Node/WASM."""
import argparse,json,os,platform,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from component_session import compiler
from portable_toolchain import run_tool

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path);p.add_argument('--require-linux',action='store_true');a=p.parse_args()
 if a.require_linux and platform.system()!='Linux':raise ValueError('Actual Linux required')
 report=dict(state='running',host_system=platform.system(),browser_tested=False,native_input_parity=False)
 try:
  selected=compiler.tools();data,receipt=compiler.build((ROOT/'packages/wasm-input-core/Input.swift').read_bytes(),selected)
  with tempfile.TemporaryDirectory(prefix='pointer-map-check-') as name:
   module=Path(name)/'input.wasm';module.write_bytes(data);env=dict(os.environ,PATH='/nonexistent');env.pop('SDKROOT',None);env.pop('DEVELOPER_DIR',None)
   result=json.loads(run_tool([selected['node'],str(ROOT/'packages/canvas-dev/pointer-map-check.mjs'),str(module)],timeout=5,limit=1024*1024,env=env))
   assert result['state']=='passed' and result['module_sha256']==receipt['module_sha256']
  report.update(state='passed',build=receipt,execution=result)
 except Exception as error:report.update(state='failed',error=str(error));raise
 finally:
  a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(state=report['state'],matrix=len(result['matrix']),events=len(result['trace']))))
if __name__=='__main__':main()
