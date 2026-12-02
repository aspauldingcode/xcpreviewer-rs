"""Backend selection and simulated-host boundaries; not actual Linux runtime evidence."""
from pathlib import Path
import tempfile,unittest,io
from contextlib import redirect_stderr
from unittest.mock import patch
import test_server as fixtures
from backend_contract import describe_backend,select_backend,require_host

class Tests(unittest.TestCase):
    def test_explicit_selection_never_silently_falls_back(self):
        self.assertEqual(select_backend('auto',None),'portable')
        with self.assertRaisesRegex(ValueError,'reference-only'):select_backend('auto','RootView')
        self.assertEqual(select_backend('native','RootView'),'native')
        self.assertEqual(select_backend('portable',None),'portable')
        with self.assertRaises(ValueError):select_backend('portable','RootView')
        with self.assertRaises(ValueError):select_backend('native',None)
    def test_linux_portable_contract_has_no_apple_dependency(self):
        value=describe_backend(None,'macos',False,host='Linux')
        self.assertEqual(value['backend'],'portable-subset');self.assertEqual(value['host_platform'],'linux')
        self.assertEqual(value['execution_kind'],'wasm');self.assertIsNone(value['apple_target'])
        self.assertFalse(value['requires_macos']);self.assertFalse(value['uses_xcode_sdk'])
        self.assertEqual(value['input_mode'],'none');require_host(value)
    def test_native_routes_are_host_gated(self):
        for target in ['macos','catalyst','ios']:
            value=describe_backend('RootView',target,True,host='Linux')
            with self.subTest(target=target),self.assertRaisesRegex(ValueError,'requires macOS'):require_host(value)
        self.assertEqual(describe_backend('RootView','catalyst',True,host='Darwin')['input_mode'],'catalyst-accessibility')
    def test_simulated_linux_native_session_rejects_before_native_or_catalog_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'View.swift';source.write_text('import SwiftUI')
            with patch('backend_contract.platform.system',return_value='Linux'),patch.object(fixtures.server,'load_profiles') as catalog,patch('subprocess.Popen') as launch:
                with self.assertRaisesRegex(ValueError,'requires macOS'):fixtures.server.Session(source,Path(tmp)/'work',factory='RootView')
            catalog.assert_not_called();launch.assert_not_called()
    def test_portable_session_skips_apple_catalog_and_reports_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'View.swift';source.write_text('Color.red')
            with patch('backend_contract.platform.system',return_value='Linux'),patch.object(fixtures.server,'load_profiles') as catalog:
                session=fixtures.server.Session(source,Path(tmp)/'work')
                try:value=session.snapshot()
                finally:session.close()
            catalog.assert_not_called();self.assertEqual(value['execution']['backend'],'portable-subset')
            self.assertEqual([p['name'] for p in value['devices']],['Portable viewport'])
    def test_linux_llvm_discovery_does_not_scan_mac_locations(self):
        server=fixtures.server
        with patch.object(server.platform,'system',return_value='Linux'),patch.dict(server.os.environ,{},clear=True),patch.object(server.shutil,'which',side_effect=lambda name:'/usr/bin/'+name),patch.object(Path,'glob',side_effect=AssertionError('Mac toolchain glob on Linux')),patch.object(Path,'is_file',side_effect=lambda:True):
            self.assertEqual(server.find_llvm(),('/usr/bin/clang','/usr/bin/wasm-ld'))
    def test_cli_contradictions_stop_before_source_or_native_work(self):
        server=fixtures.server
        for flags in [['--native-factory','RootView'],['--backend','auto','--native-factory','RootView'],['--backend','portable','--native-factory','RootView'],['--backend','native'],['--backend','portable','--platform','ios']]:
            with self.subTest(flags=flags),patch.object(server.sys,'argv',['canvas.py','unused.swift',*flags]),patch.object(server,'find_llvm',return_value=('clang','wasm-ld')),patch.object(server,'resolve_source') as source,patch.object(server,'run_decoder_build') as native,redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:server.main()
                self.assertEqual(error.exception.code,2);source.assert_not_called();native.assert_not_called()
