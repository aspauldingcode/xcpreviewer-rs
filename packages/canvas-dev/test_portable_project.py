"""Portable manifest boundary controls; no native SDK or general SwiftUI execution."""
import json,os,tempfile,unittest
from pathlib import Path
from project import resolve_source
from server import Session

class Tests(unittest.TestCase):
    def fixture(self,root):
        source=root/'Primary.swift';source.write_text('fixture')
        manifest=root/'libre-canvas.json';value=dict(schema_version=1,name='Layers',backend='portable-subset',source=source.name)
        manifest.write_text(json.dumps(value));return source,manifest,value
    def test_directory_and_manifest_bind_only_explicit_source(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name).resolve();source,manifest,value=self.fixture(root);(root/'Other.swift').write_text('unselected')
            a=resolve_source(root,None);b=resolve_source(manifest,None,'portable-subset')
            self.assertEqual(a,b);self.assertEqual(a[0],source);self.assertEqual(a[1],[])
            self.assertEqual(a[2]['format'],'libre-canvas.json');self.assertEqual(a[2]['manifest'],str(manifest))
            with self.assertRaises(ValueError):resolve_source(root,'RootView')
            with self.assertRaises(ValueError):resolve_source(root,None,'Other')
    def test_invalid_schema_and_unknown_fields_reject(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name).resolve();source,manifest,value=self.fixture(root)
            for patch in [dict(schema_version=True),dict(schema_version=2),dict(name=''),dict(name='x'*121),dict(backend='native'),dict(command='run'),dict(source=['Primary.swift'])]:
                with self.subTest(patch=patch):
                    manifest.write_text(json.dumps(dict(value,**patch)))
                    with self.assertRaises(ValueError):resolve_source(root,None)
            manifest.write_text('{"schema_version":1,"schema_version":1,"name":"Layers","backend":"portable-subset","source":"Primary.swift"}')
            with self.assertRaises(ValueError):resolve_source(root,None)
    def test_paths_bounds_and_source_encoding_reject(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name).resolve();directory=root/'project';directory.mkdir();source,manifest,value=self.fixture(directory)
            outside=root/'Outside.swift';outside.write_text('outside');(directory/'Escape.swift').symlink_to(outside)
            for path in [str(outside),'../Outside.swift','Escape.swift','missing.swift','folder.swift']:
                (directory/'folder.swift').mkdir(exist_ok=True);manifest.write_text(json.dumps(dict(value,source=path)))
                with self.subTest(path=path),self.assertRaises(ValueError):resolve_source(directory,None)
            manifest.write_text(json.dumps(value));source.write_bytes(b'\xff')
            with self.assertRaises(UnicodeError):resolve_source(directory,None)
            source.write_bytes(b'x'*(1024*1024+1))
            with self.assertRaises(ValueError):resolve_source(directory,None)
            manifest.write_text(' '*65537)
            with self.assertRaises(ValueError):resolve_source(directory,None)
            manifest.unlink();os.mkfifo(manifest)
            with self.assertRaises(ValueError):resolve_source(manifest,None)
    def test_live_nonregular_and_replaced_source_reject_before_reads(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name).resolve();source,manifest,value=self.fixture(root);primary,extras,metadata=resolve_source(root,None)
            session=Session(primary,root/'work',project=metadata)
            try:
                manifest.unlink();os.mkfifo(manifest)
                with self.assertRaisesRegex(ValueError,'regular file'):session.read_inputs()
                manifest.unlink();manifest.write_text(json.dumps(value));source.unlink();os.mkfifo(source)
                with self.assertRaisesRegex(ValueError,'regular-file'):session.read_source()
                source.unlink();outside=root.parent/(root.name+'-outside.swift')
                try:
                    outside.write_text('outside');source.symlink_to(outside)
                    with self.assertRaisesRegex(ValueError,'identity'):session.read_source()
                finally:outside.unlink(missing_ok=True)
            finally:session.close()
    def test_manifest_digest_changes_and_pinned_retarget_failure(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name).resolve();source,manifest,value=self.fixture(root);primary,extras,metadata=resolve_source(root,None)
            session=Session(primary,root/'work',project=metadata)
            try:
                first=session.read_inputs()[2];manifest.write_text(json.dumps(dict(value,name='Renamed')))
                self.assertNotEqual(first,session.read_inputs()[2]);self.assertEqual(session.project['name'],'Renamed')
                (root/'Other.swift').write_text('other');manifest.write_text(json.dumps(dict(value,source='Other.swift')))
                with self.assertRaisesRegex(ValueError,'restart'):session.read_inputs()
                self.assertEqual(session.source,source)
            finally:session.close()

if __name__=='__main__':unittest.main()
