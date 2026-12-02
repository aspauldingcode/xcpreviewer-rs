#!/usr/bin/env python3
"""Real host smoke for the bounded original WASM route; never a SwiftUI parity test."""
import argparse,hashlib,json,os,platform,shutil,signal,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from server import find_llvm


def wait_for(read,predicate,seconds=45):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        value=read()
        if predicate(value):return value
        time.sleep(.1)
    raise TimeoutError('Portable smoke observable-state deadline: '+json.dumps({k:value.get(k) for k in ['state','error','generation','revision','frame']} if isinstance(value,dict) else value))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--require-linux',action='store_true')
    parser.add_argument('--padding',action='store_true',help='Exercise WASM uniform-padding source changes')
    parser.add_argument('--project',action='store_true',help='Exercise the explicit portable project provider and manifest watch')
    parser.add_argument('--clang');parser.add_argument('--wasm-ld');parser.add_argument('--node');a=parser.parse_args()
    if a.require_linux and platform.system()!='Linux':raise RuntimeError('Actual Linux host required')
    default_clang,default_ld=find_llvm();clang=a.clang or default_clang;ld=a.wasm_ld or default_ld;node=a.node or shutil.which('node')
    if not all([clang,ld,node]):raise RuntimeError('LLVM clang/wasm-ld and Node are required')
    if not all(Path(p).is_file() for p in [clang,ld,node]):raise RuntimeError('Compiler/linker/Node executables must exist')
    # LLVM lld chooses its driver from argv[0]; preserve wasm-ld rather than resolving that symlink.
    clang,ld,node=[str(Path(p).absolute()) for p in [clang,ld,node]]
    private=Path(tempfile.mkdtemp(prefix='canvas-portable-smoke-')).resolve();source=private/'Primary.swift';original=(ROOT/'examples/canvas-primary.swift').read_text();source.write_text(original)
    if a.padding:
        original=original.replace('width: 64, height: 48','width: 17, height: 9').replace('opacity: 0.5','opacity: 1.0').replace('opacity: 0.25','opacity: 1.0')+'.padding(3)\n'
        source.write_text(original)
    manifest=private/'libre-canvas.json';project_value=dict(schema_version=1,name='Portable smoke',backend='portable-subset',source=source.name)
    if a.project:manifest.write_text(json.dumps(project_value))
    shims=private/'bin';shims.mkdir();marker=private/'xcrun-invoked';shim=shims/'xcrun'
    shim.write_text('#!/bin/sh\nprintf invoked > "'+str(marker)+'"\nexit 97\n');shim.chmod(0o700)
    environment=dict(os.environ,PATH=str(shims));environment.pop('SDKROOT',None);environment.pop('DEVELOPER_DIR',None)
    log=(private/'server.log').open('wb')
    process=subprocess.Popen([sys.executable,str(ROOT/'canvas.py'),str(private if a.project else source),'--backend','portable','--port','0','--work-dir',str(private/'work'),'--clang',clang,'--wasm-ld',ld,'--node',node],stdout=log,stderr=log,env=environment,start_new_session=True)
    result={'host_system':platform.system(),'host_machine':platform.machine(),'classification':'actual host HTTP source watch + original WASM build/Node execution','browser_rendering_tested':False,'general_swiftui_tested':False,'phone_used':False,'simulator_used':False}
    try:
        def printed_url():
            if process.poll() is not None:raise RuntimeError('Owned server exited: '+(private/'server.log').read_text()[-2000:])
            for line in (private/'server.log').read_text().splitlines():
                try:
                    value=json.loads(line)
                    if 'url' in value:return value['url']
                except ValueError:pass
            return None
        url=wait_for(printed_url,lambda value:bool(value))
        def state():return json.load(urllib.request.urlopen(url+'/api/session',timeout=3))
        def ready_after(generation,source_sha):
            def read():
                value=state()
                if value['state']=='error' and value['generation']>generation:raise RuntimeError(value['error'])
                return value
            return wait_for(read,lambda v:v['state']=='ready' and v['generation']>generation and v['frame']['source_sha256']==source_sha)
        result['stage']='initial-build'
        first=wait_for(state,lambda v:v['state'] in ['ready','error'])
        if first['state']=='error':raise RuntimeError(first['error'])
        assert first['execution']['backend']=='portable-subset' and first['execution']['execution_kind']=='wasm'
        assert not first['execution']['requires_macos'] and not first['execution']['uses_xcode_sdk'] and first['execution']['apple_target'] is None
        assert first['devices']==[{'id':'desktop','name':'Portable viewport','family':'desktop','evidence':'Original WASM subset; frame declares its own extent'}]
        def execute(value,name):
            frame=value['frame'];blob=urllib.request.urlopen(url+'/artifact/'+frame['sha256'],timeout=3).read()
            assert hashlib.sha256(blob).hexdigest()==frame['sha256'] and blob[:4]==b'\0asm'
            path=private/(name+'.wasm');path.write_bytes(blob)
            script="""const fs=require('fs'),crypto=require('crypto');(async()=>{const bytes=fs.readFileSync(process.argv[1]),module=await WebAssembly.compile(bytes);if(WebAssembly.Module.imports(module).length)throw Error('Unexpected imports');const e=(await WebAssembly.instantiate(module,{})).exports;if(e.capacity()!==16384||e.memory.buffer.byteLength!==131072)throw Error('Unexpected memory');const a=new Uint8Array(e.memory.buffer,e.pixels(),16384);a.fill(0xc3);const written=e.render(Number(process.argv[2]));console.log(JSON.stringify({written,allocation_sha256:crypto.createHash('sha256').update(a).digest('hex'),first_pixel:Array.from(a.slice(0,4)),image_sha256:crypto.createHash('sha256').update(a.slice(0,written)).digest('hex')}));})();"""
            r=subprocess.run([node,'-e',script,str(path),str(frame['stride'])],capture_output=True,text=True,timeout=5,check=True);observed=json.loads(r.stdout)
            assert observed['allocation_sha256']==frame['allocation_sha256'] and observed['written']==frame['stride']*frame['height']
            return dict(module_sha256=frame['sha256'],source_sha256=frame['source_sha256'],width=frame['width'],height=frame['height'],**observed)
        initial=execute(first,'initial')
        if a.project:
            result['stage']='manifest-change'
            assert first['source_binding']['source_path']==str(source) and first['project']['target']=='portable-subset'
            manifest.write_text(json.dumps(dict(project_value,name='Renamed portable smoke')))
            renamed=ready_after(first['generation'],initial['source_sha256'])
            assert renamed['project']['name']=='Renamed portable smoke'
            assert execute(renamed,'renamed')['allocation_sha256']==initial['allocation_sha256']
            result['stage']='manifest-invalid'
            manifest.write_text(json.dumps(dict(project_value,backend='native')))
            invalid=wait_for(state,lambda v:v['state']=='error' and 'backend must' in (v.get('error') or ''))
            assert invalid['frame']==renamed['frame'] and invalid['revision']==renamed['revision'] and invalid['generation']==renamed['generation']
            result['stage']='manifest-nonregular'
            manifest.unlink();os.mkfifo(manifest)
            nonregular=wait_for(state,lambda v:v['state']=='error' and 'regular file' in (v.get('error') or ''))
            assert nonregular['frame']==renamed['frame'] and nonregular['revision']==renamed['revision'] and nonregular['generation']==renamed['generation']
            manifest.unlink()
            result['stage']='source-nonregular'
            manifest.write_text(json.dumps(project_value));source.unlink();os.mkfifo(source)
            nonregular_source=wait_for(state,lambda v:v['state']=='error' and 'regular-file' in (v.get('error') or ''))
            assert nonregular_source['source'] is None and nonregular_source['frame']==renamed['frame']
            assert nonregular_source['generation']==renamed['generation'] and nonregular_source['revision']==renamed['revision']
            source.unlink();source.write_text(original)
            result['stage']='manifest-retarget'
            (private/'Other.swift').write_text(original)
            manifest.write_text(json.dumps(dict(project_value,source='Other.swift')))
            retarget=wait_for(state,lambda v:v['state']=='error' and 'restart' in (v.get('error') or ''))
            assert 'restart' in retarget['error'] and retarget['source_binding']['source_path']==str(source)
            assert retarget['frame']==renamed['frame'] and retarget['revision']==renamed['revision'] and retarget['generation']==renamed['generation']
            manifest.write_text(json.dumps(project_value))
            before=first
            first=ready_after(retarget['generation'],initial['source_sha256'])
            assert first['project']['name']==project_value['name']
            assert execute(first,'manifest-restored')['allocation_sha256']==initial['allocation_sha256']
            result['project_provider']=dict(format='libre-canvas.json',manifest_change_rebuilt=True,invalid_manifest_retained_frame=True,retarget_rejected=True,selected_source_pinned=True,manifest_restoration_exact_pixels=True,admission_failures_started_no_build=True,nonregular_manifest_rejected=True,nonregular_source_rejected=True,trace=[dict(step=label,generation=value['generation'],revision=value['revision'],state=value['state']) for label,value in [('initial',before),('manifest-name',renamed),('invalid-backend',invalid),('nonregular-manifest',nonregular),('nonregular-source',nonregular_source),('retarget',retarget),('manifest-restore',first)]])

        result['stage']='source-change'
        edited=original.replace('.padding(3)','.padding(8)') if a.padding else original.replace('opacity: 0.25','opacity: 0.5');assert edited!=original;source.write_text(edited);edited_sha=hashlib.sha256(edited.encode()).hexdigest()
        changed=ready_after(first['generation'],edited_sha);changed_result=execute(changed,'changed')
        assert changed_result['allocation_sha256']!=initial['allocation_sha256']
        result['stage']='failure-retention'
        source.write_text(original.replace('.padding(3)','.padding(-1)') if a.padding else 'UnsupportedSwiftUI()');failed=wait_for(state,lambda v:v['state']=='error');assert failed['revision']==changed['revision'] and failed['frame']==changed['frame']
        result['stage']='source-restoration'
        source.write_text(original);restored=ready_after(failed['generation'],initial['source_sha256']);restored_result=execute(restored,'restored');assert restored_result['module_sha256']==initial['module_sha256'] and restored_result['allocation_sha256']==initial['allocation_sha256']
        assert not marker.exists(),'Apple SDK command attempted on portable path'
        result.update(state='passed',stage='complete',execution=first['execution'],initial=initial,changed=changed_result,restored=restored_result,compile_failure_retained_frame=True,padding_modifier_exercised=a.padding,xcrun_attempted=False,source_updates_exercised=True)
    except Exception as error:
        result.update(state='failed',error_type=type(error).__name__,error=str(error).replace(str(private),'<owned-work>')[-2000:]);raise
    finally:
        process.send_signal(signal.SIGINT) if process.poll() is None else None
        try:process.wait(timeout=6)
        except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=3);raise
        log.close();result['owned_server_exit_code']=process.returncode
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    assert process.returncode==0
    print(json.dumps(result))

if __name__=='__main__':main()
