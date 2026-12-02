"""Real owned FIFO/descriptor rollback with injected prelaunch failures; no UIKit launch."""
import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from catalyst_host import CatalystHost


class Tests(unittest.TestCase):
    def check_failure(self,phase):
        with tempfile.TemporaryDirectory() as name:
            work=Path(name);preserved=work/'keep.txt';preserved.write_bytes(b'preserve')
            if phase=='collision':(work/'replies.fifo').write_bytes(b'preexisting')
            if phase=='log-collision':(work/'stderr.log').write_bytes(b'previous log')
            handles=[];fds=[];real_path_open=Path.open;real_os_open=os.open;real_fdopen=os.fdopen
            def track_file(path,*args,**kwargs):
                value=real_path_open(path,*args,**kwargs);handles.append(value);return value
            def track_fd(path,*args,**kwargs):
                if phase=='output-open' and Path(path).name=='replies.fifo':raise OSError('Deliberate output FIFO open failure')
                value=real_os_open(path,*args,**kwargs);fds.append(value);return value
            def wrap_fd(fd,*args,**kwargs):
                if phase=='output-wrap' and args[0]=='rb':raise OSError('Deliberate output stream wrapping failure')
                return real_fdopen(fd,*args,**kwargs)
            with patch.object(Path,'open',track_file),patch('catalyst_host.os.open',track_fd),patch('catalyst_host.os.fdopen',wrap_fd),patch('catalyst_host.subprocess.Popen',side_effect=OSError('Deliberate launch failure')) as launch:
                with self.assertRaises(OSError):CatalystHost(work/'Owned.app/Contents/MacOS/Owned',work,390,844,2,work/'activator')
            self.assertTrue(all(handle.closed for handle in handles),'Startup leaked its log stream')
            for fd in fds:
                with self.assertRaises(OSError,msg='Startup leaked a FIFO descriptor'):os.fstat(fd)
            self.assertFalse((work/'commands.fifo').exists(),'Startup left its created FIFO')
            if phase=='collision':self.assertEqual((work/'replies.fifo').read_bytes(),b'preexisting')
            else:self.assertFalse((work/'replies.fifo').exists())
            self.assertEqual(preserved.read_bytes(),b'preserve')
            if phase=='log-collision':self.assertEqual((work/'stderr.log').read_bytes(),b'previous log')
            if phase!='launch':launch.assert_not_called()
    def test_second_fifo_collision_closes_owned_log_and_preserves_existing_file(self):self.check_failure('collision')
    def test_second_fifo_open_failure_closes_first_descriptor_and_removes_owned_fifos(self):self.check_failure('output-open')
    def test_launch_failure_closes_streams_and_removes_owned_fifos(self):self.check_failure('launch')
    def test_existing_log_is_preserved_without_launch(self):self.check_failure('log-collision')
    def test_output_stream_wrap_failure_closes_raw_and_transferred_descriptors(self):self.check_failure('output-wrap')


if __name__=='__main__':unittest.main()
