"""Read-only save admission and real file watching with a synthetic renderer."""
import json,tempfile,threading,unittest,urllib.error,urllib.request
from pathlib import Path
import test_server as fixtures


class Tests(unittest.TestCase):
    def session(self,read_only=True):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);root=Path(tmp.name)
        source=root/'Preview.swift';source.write_text('A')
        session=fixtures.SyntheticBuilder(source,root/'work',read_only=read_only,debounce=.01);self.addCleanup(session.close)
        return source,session
    def test_readonly_direct_save_rejects_before_source_or_tempfile_mutation(self):
        source,session=self.session();before=source.stat();names=set(source.parent.iterdir())
        with self.assertRaises(PermissionError):session.save('B',fixtures.server.sha(b'A'))
        self.assertEqual(source.read_text(),'A');self.assertEqual(source.stat().st_mtime_ns,before.st_mtime_ns)
        self.assertEqual(set(source.parent.iterdir()),names);self.assertFalse(session.snapshot()['source_editable'])
    def test_readonly_authorized_http_save_is403(self):
        source,session=self.session();http=fixtures.server.make_server(session)
        threading.Thread(target=http.serve_forever,daemon=True).start();self.addCleanup(http.server_close);self.addCleanup(http.shutdown)
        base='http://'+http.authority
        request=urllib.request.Request(base+'/api/source',data=json.dumps(dict(source='B',expected_sha256=fixtures.server.sha(b'A'))).encode(),headers={'Origin':base,'Content-Type':'application/json','X-Canvas-Token':http.token})
        with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(request,timeout=3)
        self.assertEqual(error.exception.code,403);self.assertIn('read-only',json.load(error.exception)['error'])
        self.assertEqual(source.read_text(),'A')
    def test_readonly_external_changes_failure_and_recovery_still_watch(self):
        source,session=self.session();session.start();fixtures.wait_for(lambda:session.snapshot()['revision']==1)
        source.write_text('B');fixtures.wait_for(lambda:session.snapshot()['revision']==2);accepted=session.snapshot()
        source.write_text('bad');fixtures.wait_for(lambda:session.snapshot()['state']=='error')
        self.assertEqual(session.snapshot()['frame'],accepted['frame']);self.assertEqual(session.snapshot()['revision'],2)
        source.write_text('C');fixtures.wait_for(lambda:session.snapshot()['revision']==3)
        session.configure(dict(read_only=False,source_editable=True))
        self.assertFalse(session.snapshot()['source_editable']);self.assertEqual(source.read_text(),'C')
        with self.assertRaises(PermissionError):session.save('D',fixtures.server.sha(b'C'))
    def test_default_editable_source_retains_save(self):
        source,session=self.session(False);self.assertTrue(session.snapshot()['source_editable'])
        session.save('B',fixtures.server.sha(b'A'));self.assertEqual(source.read_text(),'B')


if __name__=='__main__':unittest.main()
