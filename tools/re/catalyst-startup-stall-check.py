#!/usr/bin/env python3
"""Owned UIKit app with deliberately withheld command polling; no device/browser use."""
import argparse,hashlib,json,os,platform,shutil,signal,subprocess,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from server import native_controller
from catalyst_capture import prepare
from catalyst_host import CatalystHost


def identity(pid):return subprocess.run(['/bin/ps','-p',str(pid),'-o','comm='],capture_output=True,text=True,timeout=2).stdout.strip()


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    assert platform.system()=='Darwin'
    private=Path(tempfile.mkdtemp(prefix='catalyst-startup-stall-'));build=private/'build';build.mkdir();work=private/'live'
    source=build/'Source.swift';source.write_text('import SwiftUI\n@MainActor func makePreview() -> some View { Text("Owned stalled-startup control") }\n')
    variant=[];signals=[];host=None;native_pid=None
    real_kill=os.kill;real_killpg=os.killpg
    result=dict(classification='actual owned public UIKit process with command-poll startup deliberately withheld',phone_used=False,simulator_used=False,browser_tested=False,main_thread_deadlock_tested=False,signals=[])
    def run(command,*,json_output=True,timeout=10):
        for item in command:
            path=Path(str(item))
            if path.name=='CatalystHost.swift' and path.is_file():
                text=path.read_text();needle='self.runner?.start()';assert text.count(needle)==1
                changed=text.replace(needle,'/* owned test: deliberately withhold command polling */');path.write_text(changed)
                variant.append(dict(original_sha256=hashlib.sha256(text.encode()).hexdigest(),variant_sha256=hashlib.sha256(changed.encode()).hexdigest()))
        value=subprocess.run(command,capture_output=True,timeout=timeout)
        if value.returncode:raise RuntimeError(value.stderr.decode(errors='replace')[-1500:])
        return json.loads(value.stdout) if json_output else value.stdout
    def record_kill(pid,sig):
        assert pid==native_pid and identity(pid)==str(host.executable),'Refusing signal outside exact owned native identity'
        signals.append(dict(target='owned-native-app',signal=sig));return real_kill(pid,sig)
    def record_group(pid,sig):
        assert pid==host.process.pid,'Refusing signal outside owned LaunchServices helper group'
        signals.append(dict(target='owned-helper-group',signal=sig));return real_killpg(pid,sig)
    try:
        with native_controller(wait_seconds=9):
            executable,metadata,_=prepare(run,source,[],'makePreview',build,390,640,'light',2,live=True)
            work.mkdir();shutil.copytree(executable.parents[2],work/'Owned.app');executable=work/'Owned.app/Contents/MacOS/UIKitCompatibility'
            host=CatalystHost(executable,work,390,640,2,Path('/usr/bin/true'))
            deadline=time.monotonic()+10
            while not (work/'host.pid').is_file() and time.monotonic()<deadline:time.sleep(.05)
            native_pid=int((work/'host.pid').read_text());assert identity(native_pid)==str(host.executable)
            started=time.monotonic()
            try:host.request('capture')
            except RuntimeError as error:assert str(error)=='Native input exceeded 8 seconds';result['capture_error']=str(error)
            else:raise AssertionError('Withheld poll unexpectedly produced a frame')
            result['request_seconds']=round(time.monotonic()-started,3);assert 7.5<=result['request_seconds']<11
            assert host.native_pid is None,'Control must exercise on-disk PID fallback before any capture receipt'
            assert not (work/'frame.bplist').exists(),'Stalled startup unexpectedly published a frame'
            started=time.monotonic()
            with patch('catalyst_host.os.kill',record_kill),patch('catalyst_host.os.killpg',record_group):host.close()
            result['close_seconds']=round(time.monotonic()-started,3);assert result['close_seconds']<8
            assert signals and signals[0]==dict(target='owned-native-app',signal=signal.SIGKILL)
            assert identity(native_pid)!=str(host.executable)
            assert host.process.poll() is not None and host.process.stdin.closed and host.process.stdout.closed and host.stderr.closed
            assert not work.exists()
            result.update(state='passed',signals=signals,target=metadata['deployment_target'],sdk=metadata['sdk_version'],variant=variant,pid_file_fallback=True,no_frame_published=True,helper_exit_code=host.process.returncode,owned_native_executable_absent=True,streams_closed=True,work_fifos_removed=True)
        with native_controller():result['controller_reacquired']=True
    except Exception as error:
        result.update(state='failed',signals=signals,error_type=type(error).__name__,error=str(error).replace(str(private),'<owned-work>')[-2000:]);raise
    finally:
        try:
            if host and not host.closed:host.close()
            # Rescue only this test's independently identity-checked app if cleanup failed.
            if host and native_pid and identity(native_pid)==str(host.executable):
                real_kill(native_pid,signal.SIGKILL);result['rescue_signal']=True
        finally:
            args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
