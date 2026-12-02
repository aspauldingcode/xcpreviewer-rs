"""Source identity contracts; no native producer or Apple SDK needed."""
import json,tempfile,threading,unittest,urllib.request
from pathlib import Path
import test_server as fixtures
from source_binding import describe_source_binding


class Tests(unittest.TestCase):
    def test_same_named_files_keep_distinct_selected_paths(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name).resolve();values=[]
            for folder in ['original','copy']:
                source=root/folder/'Preview <One>.swift';source.parent.mkdir();source.write_text('A')
                session=fixtures.server.Session(source,root/(folder+'-work'))
                try:values.append(session.snapshot()['source_binding'])
                finally:session.close()
            self.assertNotEqual(values[0]['source_path'],values[1]['source_path'])
            self.assertTrue(all(v['watch_scope']=='source-file' and v['project_path'] is None for v in values))
    def test_project_identity_uses_metadata_without_host_or_factory_inference(self):
        value=describe_source_binding(Path('/workspace/Sources/View.swift'),dict(manifest='/workspace/Project/project.json',name='Selected',target='App'))
        self.assertEqual(value,dict(schema_version=1,source_path='/workspace/Sources/View.swift',project_path='/workspace/Project',project_name='Selected',target='App',watch_scope='project-local-swift-and-manifest'))
    def test_http_identity_remains_available_when_selected_file_disappears(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name).resolve();source=root/'Preview.swift';source.write_text('A');session=fixtures.server.Session(source,root/'work',read_only=True)
            http=fixtures.server.make_server(session);threading.Thread(target=http.serve_forever,daemon=True).start()
            try:
                before=session.snapshot()['source_binding'];source.unlink()
                value=json.load(urllib.request.urlopen('http://'+http.authority+'/api/session',timeout=3))
                self.assertEqual(value['source_binding'],before);self.assertIsNone(value['source']);self.assertFalse(value['source_editable'])
            finally:http.shutdown();http.server_close();session.close()


if __name__=='__main__':unittest.main()
