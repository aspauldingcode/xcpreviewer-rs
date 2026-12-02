"""Toolchain routing/ABI controls are simulated; process bounds use real owned children."""
import io,json,os,signal,sys,tempfile,unittest
from pathlib import Path
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import patch
from types import SimpleNamespace
import test_server as fixtures
from portable_toolchain import check_portable_toolchain,run_tool,ToolFailure


class Tests(unittest.TestCase):
    def simulated(self,wrong=False):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);ld=root/'wasm-ld';ld.symlink_to(Path(sys.executable))
            calls=[]
            def run(args,**kwargs):
                calls.append(args)
                if '--version' in args:return b'Simulated tool identity\n'
                if '-o' in args:
                    Path(args[args.index('-o')+1]).write_bytes(b'\0asm\x01\0\0\0');return b''
                return json.dumps(dict(probe=0 if wrong else 22,memory_bytes=131072,imports=0)).encode()
            result=check_portable_toolchain(sys.executable,str(ld),sys.executable,runner=run,pillow_available=True)
            return result,calls,str(ld)
    def test_preserves_linker_invocation_basename_and_reports_resolved_identity(self):
        result,calls,ld=self.simulated();self.assertTrue(result['ok'])
        self.assertEqual(result['tools']['wasm_ld']['invocation'],ld)
        self.assertNotEqual(result['tools']['wasm_ld']['resolved_path'],ld)
        self.assertIn('-fuse-ld='+ld,next(call for call in calls if '-o' in call))
    def test_wrong_runtime_abi_receipt_rejects(self):
        result,_,_=self.simulated(True);self.assertFalse(result['ok']);self.assertEqual(result['stage'],'execute')
    def test_missing_tool_rejects_before_subprocess(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch('portable_toolchain.run_tool') as run:
                value=check_portable_toolchain(str(Path(tmp)/'missing'),sys.executable,sys.executable,pillow_available=True)
            self.assertFalse(value['ok']);run.assert_not_called()
    def test_cli_check_without_source_never_constructs_session_or_resolves_sources(self):
        server=fixtures.server
        with patch.object(server.sys,'argv',['canvas.py','--check-toolchain']),patch.object(server,'check_portable_toolchain',return_value={'ok':True}) as check,patch.object(server,'resolve_source') as source,patch.object(server,'Session') as session,redirect_stdout(io.StringIO()):
            self.assertEqual(server.main(),0)
        check.assert_called_once();source.assert_not_called();session.assert_not_called()
    def test_cli_native_check_and_normal_missing_source_reject_before_source_work(self):
        server=fixtures.server
        for flags in [['--check-toolchain','--backend','native','--native-factory','RootView'],[]]:
            with self.subTest(flags=flags),patch.object(server.sys,'argv',['canvas.py',*flags]),patch.object(server,'resolve_source') as source,patch.object(server,'Session') as session,redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:server.main()
                self.assertEqual(error.exception.code,2);source.assert_not_called();session.assert_not_called()
    def test_timeout_stops_and_reaps_owned_root(self):
        with self.assertRaises(ToolFailure) as error:run_tool([sys.executable,'-c','import time;time.sleep(10)'],timeout=.1)
        self.assertTrue(error.exception.cleanup['root_reaped']);self.assertEqual(error.exception.cleanup['returncode'],-signal.SIGKILL)
    def test_output_budget_rejects_real_owned_child(self):
        with self.assertRaises(ToolFailure) as error:run_tool([sys.executable,'-c','import os;os.write(1,b"x"*131072)'],timeout=2,limit=1024)
        self.assertIn('output',str(error.exception));self.assertTrue(error.exception.cleanup['root_reaped'])
    def test_interrupt_stops_owned_group_and_preserves_interrupt(self):
        from unittest.mock import Mock
        process=SimpleNamespace(pid=123,returncode=-signal.SIGKILL,poll=Mock(return_value=None),wait=Mock(side_effect=[KeyboardInterrupt(),None]))
        with patch('portable_toolchain.subprocess.Popen',return_value=process),patch('portable_toolchain.os.killpg') as kill:
            with self.assertRaises(KeyboardInterrupt):run_tool(['owned-tool'])
        kill.assert_called_once_with(123,signal.SIGKILL);self.assertEqual(process.wait.call_count,2)
    def test_interrupt_after_root_exit_does_not_signal_a_reused_group(self):
        from unittest.mock import Mock
        process=SimpleNamespace(pid=123,returncode=0,poll=Mock(return_value=0),wait=Mock(side_effect=[KeyboardInterrupt(),None]))
        with patch('portable_toolchain.subprocess.Popen',return_value=process),patch('portable_toolchain.os.killpg') as kill:
            with self.assertRaises(KeyboardInterrupt):run_tool(['owned-tool'])
        kill.assert_not_called()
    def test_version_failure_names_the_active_tool(self):
        def fail(args,**kwargs):
            self.assertEqual(kwargs['timeout'],10)
            raise ToolFailure('owned timeout',dict(root_reaped=True,returncode=-9))
        result=check_portable_toolchain(sys.executable,sys.executable,sys.executable,runner=fail,pillow_available=True)
        self.assertEqual(result['active_tool'],'clang');self.assertEqual(result['stage'],'versions')
        self.assertEqual(result['cleanup'],dict(root_reaped=True,returncode=-9))
    def test_missing_pillow_rejects_before_tool_execution(self):
        with patch('portable_toolchain.run_tool') as run:
            value=check_portable_toolchain(sys.executable,sys.executable,sys.executable,pillow_available=False)
        self.assertFalse(value['ok']);self.assertEqual(value['stage'],'dependencies');run.assert_not_called()


if __name__=='__main__':unittest.main()
