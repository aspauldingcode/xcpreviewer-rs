"""Synthetic signal-admission controls; native stalled-startup evidence is separate."""
import io,signal,subprocess,tempfile,threading,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
from catalyst_host import CatalystHost


class Tests(unittest.TestCase):
    def check_identity(self,matches):
        with tempfile.TemporaryDirectory() as name:
            host=CatalystHost.__new__(CatalystHost);host.work=Path(name)/'owned';host.work.mkdir()
            host.action_lock=threading.Lock();host.lock=threading.Lock();host.closed=False
            host.native_pid=None;host.executable=Path('/owned/App.app/Contents/MacOS/App')
            (host.work/'host.pid').write_text('123')
            host.process=SimpleNamespace(pid=456,stdin=io.BytesIO(),stdout=io.BytesIO(),wait=Mock(side_effect=[subprocess.TimeoutExpired('owned helper',2),0]),poll=Mock(return_value=None));host.stderr=io.BytesIO()
            command=subprocess.CompletedProcess([],0,str(host.executable) if matches else '/other/owned/control',b'')
            with patch('catalyst_host.subprocess.run',return_value=command) as inspect,patch('catalyst_host.os.kill') as kill,patch('catalyst_host.os.killpg') as group:
                host.close()
            self.assertEqual(inspect.call_args.args[0],['/bin/ps','-p','123','-o','comm='])
            self.assertEqual(inspect.call_args.kwargs['timeout'],2)
            if matches:kill.assert_called_once_with(123,signal.SIGKILL)
            else:kill.assert_not_called()
            group.assert_not_called();self.assertFalse(host.work.exists())
            self.assertTrue(host.process.stdin.closed and host.process.stdout.closed and host.stderr.closed)
    def test_exact_owned_executable_admits_stalled_native_signal(self):self.check_identity(True)
    def test_mismatched_pid_file_executable_never_receives_signal(self):self.check_identity(False)


if __name__=='__main__':unittest.main()
