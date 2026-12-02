#!/usr/bin/env python3
"""Actual portable preflight CLI controls on the current POSIX host; no user source."""
import argparse,json,os,platform,shlex,signal,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from server import find_llvm


def absent(pid):return not subprocess.run(['/bin/ps','-p',str(pid),'-o','state='],capture_output=True,text=True,timeout=2).stdout.strip()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--require-linux',action='store_true')
    p.add_argument('--clang');p.add_argument('--wasm-ld');p.add_argument('--node');a=p.parse_args()
    if a.require_linux and platform.system()!='Linux':raise ValueError('Actual Linux host required')
    default_clang,default_ld=find_llvm();clang=a.clang or default_clang;ld=a.wasm_ld or default_ld;node=a.node or __import__('shutil').which('node')
    result=dict(classification='actual portable preflight CLI success/missing/timeout/interrupt controls',host_system=platform.system(),phone_used=False,simulator_used=False);process=None;tool_pid=None;stage='setup'
    with tempfile.TemporaryDirectory(prefix='portable-toolchain-controls-') as directory:
        root=Path(directory);shims=root/'bin';shims.mkdir();marker=root/'xcrun-invoked';shim=shims/'xcrun';shim.write_text('#!/bin/sh\nprintf invoked > '+shlex.quote(str(marker))+'\nexit 97\n');shim.chmod(0o700)
        env=dict(os.environ,PATH=str(shims));env.pop('SDKROOT',None);env.pop('DEVELOPER_DIR',None)
        source=root/'missing-source.swift';work=root/'must-not-create'
        command=[sys.executable,str(ROOT/'canvas.py'),str(source),'--check-toolchain','--backend','portable','--work-dir',str(work),'--clang',str(clang),'--wasm-ld',str(ld),'--node',str(node)]
        try:
            stage='positive';value=subprocess.run(command,capture_output=True,text=True,env=env,timeout=60)
            if value.returncode:
                try:result['failed_probe']=json.loads(value.stdout)
                except ValueError:pass
                raise RuntimeError(value.stderr or value.stdout or 'Probe exited '+str(value.returncode))
            positive=json.loads(value.stdout);assert positive['ok'] and positive['execution']==dict(probe=22,memory_bytes=131072,imports=0)
            result['positive']=positive
            stage='missing';missing=list(command);missing[missing.index('--clang')+1]=str(root/'absent-clang');value=subprocess.run(missing,capture_output=True,text=True,env=env,timeout=5)
            negative=json.loads(value.stdout);assert value.returncode==1 and not negative['ok'] and negative['stage']=='paths';result['missing_tool']=dict(exit_code=1,stage='paths')
            body=root/'hung-body.py';pidfile=root/'tool.pid';body.write_text('from pathlib import Path\nimport os,time\nPath('+repr(str(pidfile))+').write_text(str(os.getpid()))\ntime.sleep(30)\n')
            hang=root/'hung-clang';hang.write_text('#!/bin/sh\nexec '+shlex.quote(sys.executable)+' '+shlex.quote(str(body))+' "$@"\n');hang.chmod(0o700)
            stalled=list(command);stalled[stalled.index('--clang')+1]=str(hang)
            stage='timeout';started=time.monotonic();value=subprocess.run(stalled,capture_output=True,text=True,env=env,timeout=15);timeout=json.loads(value.stdout)
            assert value.returncode==1 and timeout['stage']=='versions' and timeout['cleanup']==dict(root_reaped=True,returncode=-signal.SIGKILL)
            assert absent(int(pidfile.read_text()));result['timeout']=dict(exit_code=1,elapsed_seconds=round(time.monotonic()-started,3),cleanup=timeout['cleanup'])
            stage='interrupt';pidfile.unlink();process=subprocess.Popen(stalled,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env,start_new_session=True)
            end=time.monotonic()+2
            while not pidfile.exists() and time.monotonic()<end:
                assert process.poll() is None;time.sleep(.02)
            tool_pid=int(pidfile.read_text());process.send_signal(signal.SIGINT);stdout,stderr=process.communicate(timeout=5)
            assert process.returncode!=0 and 'KeyboardInterrupt' in stderr and absent(tool_pid)
            result['interrupt']=dict(exit_code=process.returncode,owned_tool_root_absent=True,interrupt_preserved=True)
            assert not source.exists() and not work.exists() and not marker.exists()
            result.update(state='passed',source_and_work_untouched=True,xcrun_attempted=False)
        except Exception as error:
            result.update(state='failed',stage=stage,error_type=type(error).__name__,error=str(error).replace(str(root),'<owned-control>')[-2200:]);raise
        finally:
            if process and process.poll() is None:
                process.send_signal(signal.SIGINT)
                try:process.communicate(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.communicate(timeout=2);result['forced_cli_stop']=True
            if tool_pid and not absent(tool_pid):
                # Only this test's unique generated program may be rescued.
                cmd=subprocess.run(['/bin/ps','-p',str(tool_pid),'-o','command='],capture_output=True,text=True,timeout=2).stdout
                if str(body) in cmd:os.killpg(tool_pid,signal.SIGKILL);result.update(state='failed',rescued_owned_tool=True)
            a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    assert result['state']=='passed';print(json.dumps(result))


if __name__=='__main__':main()
