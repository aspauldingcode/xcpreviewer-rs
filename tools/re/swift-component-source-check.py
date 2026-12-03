#!/usr/bin/env python3
"""Real source watcher/compiler/Node admission and last-good controls; not a browser test."""
import argparse,contextlib,hashlib,json,platform,sys,tempfile,time,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from component_session import ComponentSession,compiler
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--require-linux',action='store_true')
    for key in ['swiftc','clang','wasm-ld','node']:p.add_argument('--'+key)
    a=p.parse_args()
    if a.require_linux and platform.system()!='Linux':raise ValueError('Actual Linux host required')
    report=dict(host_system=platform.system(),apple_sdk_used=False,swiftui_qualified=False,browser_tested=False,stages=[])
    session=None
    try:
        with tempfile.TemporaryDirectory(prefix='canvas-component-check-') as name,contextlib.ExitStack() as cleanup:
            root=Path(name);source=root/'Preview.swift';original=(ROOT/'packages/wasm-input-core/Input.swift').read_text();source.write_text(original)
            selected=compiler.tools(a.swiftc,a.clang,a.wasm_ld,a.node);session=ComponentSession(source,root/'work',selected);cleanup.callback(session.close);session.start()
            def wait(state,digest):
                deadline=time.monotonic()+90
                while time.monotonic()<deadline:
                    s=session.snapshot()
                    if s['source_sha256']==digest:
                        if state=='error' and s['state']=='ready' and s['frame']['source_sha256']==digest:raise RuntimeError('Failure control unexpectedly admitted')
                        if state=='ready' and s['state']=='error' and s['attempts'] and s['attempts'][-1].get('source_sha256')==digest:raise RuntimeError('Expected build failed: '+str(s['error']))
                    if s['state']==state and s['source_sha256']==digest:
                        if state=='ready' and s['frame']['source_sha256']==digest:return s
                        if state=='error' and s['attempts'] and s['attempts'][-1].get('source_sha256')==digest:return s
                    time.sleep(.04)
                raise RuntimeError('Bounded watcher phase timed out: '+state)
            def digest(text):return hashlib.sha256(text.encode()).hexdigest()
            first=wait('ready',digest(original));assert first['frame']['source_sha256']==digest(original)
            report['stages'].append(dict(phase='original',frame=first['frame']))
            changed=original.replace('pointer[at] = 0','pointer[at] = inside && value == 0 ? 255 : 0').replace('pointer[at+2] = inside && value == 0 ? 255 : 0','pointer[at+2] = 0')
            source.write_text(changed);red=wait('ready',digest(changed));expected=bytes(v for y in range(40) for x in range(48) for v in ((255,0,0,255) if 8<=x<40 and 8<=y<32 else (0,0,0,0)))
            assert red['frame']['pixel_sha256']==hashlib.sha256(expected).hexdigest() and red['frame']['instance_generation']>first['frame']['instance_generation']
            report['stages'].append(dict(phase='real-source-color-change',frame=red['frame']))
            render='public func canvasRender(_ stride: UInt32) -> UInt32 {'
            assert render in changed
            failures=[('swift-compile-failure',changed+'\nthis is invalid Swift\n',None),('runtime-abi-failure',changed.replace('canvasWidth() -> UInt32 { 48 }','canvasWidth() -> UInt32 { 47 }'),'Component geometry/memory mismatch'),('runtime-render-trap',changed.replace(render,render+'\n    precondition(stride != 192)'),'unreachable'),('runtime-render-deadline',changed.replace(render,render+'\n    while stride == 192 { _ = canvas_capacity() }'),'Tool command exceeded 5 seconds')]
            for phase,text,expected_error in failures:
                began=time.monotonic()
                source.write_text(text);failed=wait('error',digest(text));assert failed['frame']==red['frame']
                if expected_error:assert expected_error in failed['error'],(phase,failed['error'])
                tool_cleanup=failed['attempts'][-1]['tool_cleanup'];assert tool_cleanup['root_reaped'] is True and tool_cleanup['returncode']!=0
                retained=hashlib.sha256(session.blobs[red['frame']['sha256']]).hexdigest();assert retained==red['frame']['sha256']
                if phase=='runtime-render-deadline':assert tool_cleanup['returncode']==-9
                report['stages'].append(dict(phase=phase,frame_retained=True,retained_module_sha256=retained,source_sha256=digest(text),tool_cleanup=tool_cleanup,elapsed_ms=round((time.monotonic()-began)*1000),error=failed['error'].replace(str(root),'<owned-work>')[-1200:]))
            source.write_text(original);restored=wait('ready',digest(original));assert restored['frame']['pixel_sha256']==first['frame']['pixel_sha256'] and restored['frame']['source_sha256']==first['frame']['source_sha256'] and restored['frame']['instance_generation']>red['frame']['instance_generation']
            report['stages'].append(dict(phase='restore',frame=restored['frame']))
            receipts=[v for v in session.attempts if v.get('state')=='passed'];assert len(receipts)==3
            report['compiler_version']=receipts[-1]['compiler_version'];report['tools']=receipts[-1]['tools']
            session.refresh();deadline=time.monotonic()+3
            while session.snapshot()['state']!='building' and time.monotonic()<deadline:time.sleep(.01)
            assert session.snapshot()['state']=='building';started=time.monotonic();session.close();report['close_while_building_seconds']=round(time.monotonic()-started,3);assert not session.thread.is_alive();session=None
            source.unlink();source.symlink_to(ROOT/'packages/wasm-input-core/Input.swift')
            probe=ComponentSession.__new__(ComponentSession);probe.source=source
            try:probe.read_source();raise AssertionError('Replacement symlink admitted')
            except OSError:pass
            source.unlink();os.mkfifo(source)
            try:probe.read_source();raise AssertionError('Replacement FIFO admitted')
            except ValueError:pass
            report.update(state='passed',watcher_joined=True,source_symlink_rejected=True,source_fifo_rejected=True,original_user_project_changed=False)
    except Exception as error:report.update(state='failed',error=str(error));raise
    finally:
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
if __name__=='__main__':main()
