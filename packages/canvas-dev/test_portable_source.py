"""Source admission is parser-only; subprocess denial proves no tool invocation here."""
import io,json,tempfile,unittest
from pathlib import Path
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import patch
import test_server as fixtures
from portable_source import check_source

ROOT=Path(__file__).resolve().parents[2]

class Tests(unittest.TestCase):
    def test_original_subset_and_explicit_project_agree(self):
        for source in [ROOT/'examples/canvas-primary.swift',ROOT/'examples/portable-layers']:
            value=check_source(source)
            self.assertTrue(value['ok']);self.assertEqual(value['config'],dict(width=64,height=48,alphas=[4,2,8],reverse=0))
            self.assertFalse(value['compiler_executed']);self.assertFalse(value['general_swiftui_qualified'])
    def test_unsupported_source_and_bounds_reject(self):
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)/'Input.swift'
            for text in ['Text("Hello")','Button("Tap") {}','@State var count = 0','é','x'*4097]:
                path.write_text(text);value=check_source(path)
                self.assertFalse(value['ok']);self.assertIn(value['stage'],['read','parse'])
    def test_missing_source_and_nonregular_manifest_report_binding_failure(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);value=check_source(root/'missing.swift');self.assertFalse(value['ok']);self.assertEqual(value['stage'],'binding')
            manifest=root/'libre-canvas.json';manifest.mkdir();value=check_source(manifest)
            self.assertFalse(value['ok']);self.assertEqual(value['stage'],'binding')
    def test_cli_never_constructs_session_or_launches_tool(self):
        server=fixtures.server
        with patch.object(server.sys,'argv',['canvas.py',str(ROOT/'examples/portable-layers'),'--check-source','--backend','portable','--clang','/absent-clang','--work-dir','/must-not-create']),patch.object(server,'Session') as session,patch.object(server.subprocess,'Popen') as child,redirect_stdout(io.StringIO()) as out:
            self.assertEqual(server.main(),0)
        session.assert_not_called();child.assert_not_called();self.assertTrue(json.loads(out.getvalue())['ok'])
    def test_cli_unsupported_source_returns_json_failure_without_session(self):
        server=fixtures.server
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)/'View.swift';path.write_text('Text("Unsupported")')
            with patch.object(server.sys,'argv',['canvas.py',str(path),'--check-source']),patch.object(server,'Session') as session,redirect_stdout(io.StringIO()) as out:
                self.assertEqual(server.main(),1)
            self.assertEqual(json.loads(out.getvalue())['stage'],'parse');session.assert_not_called()
    def test_cli_invalid_selection_and_missing_source_reject(self):
        server=fixtures.server
        for flags in [['--check-source'],['--check-source','--check-toolchain'],['--check-source','--backend','native','--native-factory','RootView']]:
            with patch.object(server.sys,'argv',['canvas.py',*flags]),redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as e:server.main()
                self.assertEqual(e.exception.code,2)

if __name__=='__main__':unittest.main()
