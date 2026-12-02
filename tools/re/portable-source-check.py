#!/usr/bin/env python3
"""Actual parser-only CLI controls with all selected tools replaced by rejection sentinels."""
import argparse,hashlib,json,os,platform,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--require-linux',action='store_true');a=p.parse_args()
    if a.require_linux and platform.system()!='Linux':raise ValueError('Actual Linux host required')
    result=dict(classification='actual parser-only CLI admission controls',host_system=platform.system(),phone_used=False,simulator_used=False)
    with tempfile.TemporaryDirectory(prefix='canvas-source-check-') as directory:
        root=Path(directory).resolve();source=root/'Primary.swift';text=(ROOT/'examples/canvas-primary.swift').read_text();source.write_text(text)
        manifest=root/'libre-canvas.json';manifest.write_text(json.dumps(dict(schema_version=1,name='Source check',backend='portable-subset',source=source.name)))
        marker=root/'tool-invoked';sentinel=root/'reject-tool';sentinel.write_text('#!/bin/sh\nprintf invoked > "'+str(marker)+'"\nexit 97\n');sentinel.chmod(0o700)
        env=dict(os.environ,PATH=str(root));env.pop('SDKROOT',None);env.pop('DEVELOPER_DIR',None)
        work=root/'must-not-create'
        command=[sys.executable,str(ROOT/'canvas.py'),str(root),'--check-source','--backend','portable','--work-dir',str(work),'--clang',str(sentinel),'--wasm-ld',str(sentinel),'--node',str(sentinel)]
        try:
            value=subprocess.run(command,env=env,capture_output=True,text=True,timeout=10)
            positive=json.loads(value.stdout);assert value.returncode==0 and positive['ok'] and positive['config']==dict(width=64,height=48,alphas=[4,2,8],reverse=0)
            assert not positive['compiler_executed'] and not positive['wasm_executed']
            assert positive['source_binding']['source_path']==str(source)
            failures=[]
            for name,invalid,stage in [('text','Text("Hello")','parse'),('state','@State var count = 0','parse'),('geometry',text.replace('width: 64','width: 65'),'parse'),('alpha',text.replace('opacity: 0.25','opacity: 0.3'),'parse'),('unicode','é','read'),('size','x'*4097,'read')]:
                source.write_text(invalid);value=subprocess.run(command,env=env,capture_output=True,text=True,timeout=10);failure=json.loads(value.stdout)
                assert value.returncode==1 and not failure['ok'] and failure['stage']==stage
                failures.append(dict(case=name,stage=stage,exit_code=value.returncode))
            source.write_text(text);value=subprocess.run(command,env=env,capture_output=True,text=True,timeout=10);restored=json.loads(value.stdout)
            assert value.returncode==0 and restored==positive
            assert hashlib.sha256(source.read_bytes()).hexdigest()==positive['source_sha256']
            assert not marker.exists() and not work.exists()
            positive['source_binding']['source_path']='<owned-project>/Primary.swift';positive['source_binding']['project_path']='<owned-project>'
            result.update(state='passed',positive=positive,failures=failures,restored_report_exact=True,tools_invoked=False,persistent_work_created=False)
        except Exception as error:result.update(state='failed',error_type=type(error).__name__,error=str(error).replace(str(root),'<owned-project>')[-1800:]);raise
        finally:
            a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':main()
