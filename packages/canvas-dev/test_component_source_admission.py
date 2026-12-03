import os,sys,tempfile,subprocess,unittest,time,hashlib
from unittest.mock import patch
from component_session import ComponentSession,compiler
from pathlib import Path
from portable_toolchain import ToolFailure
ROOT=Path(__file__).resolve().parents[2]
class SourceAdmission(unittest.TestCase):
 def test_failed_tool_cleanup_receipt_is_retained(self):
  # Simulated tool failure; real controller/file/watcher. Runtime campaign is separate.
  with tempfile.TemporaryDirectory() as name:
   root=Path(name);source=root/'Input.swift';source.write_bytes(b'owned source')
   session=ComponentSession(source,root/'work',{})
   receipt=dict(root_reaped=True,returncode=-9)
   try:
    with patch.object(compiler,'build',side_effect=ToolFailure('Tool command exceeded 5 seconds',receipt)):
     session.start();deadline=time.monotonic()+1.5
     while session.snapshot()['state']!='error' and time.monotonic()<deadline:time.sleep(.02)
     self.assertEqual(session.snapshot()['state'],'error')
     self.assertEqual(session.snapshot()['attempts'][-1]['tool_cleanup'],receipt)
   finally:session.close()
 def test_cli_rejects_fifo_before_build(self):
  with tempfile.TemporaryDirectory() as name:
   root=Path(name);fifo=root/'Input.swift';os.mkfifo(fifo)
   result=subprocess.run([sys.executable,str(ROOT/'packages/wasm-input-core/build.py'),str(fifo),'--bundle-out',str(root/'bundle')],capture_output=True,text=True,timeout=1)
   self.assertNotEqual(result.returncode,0);self.assertIn('regular file',result.stderr);self.assertFalse((root/'bundle').exists())
 def test_stale_discard_retries_even_if_source_returns_to_old_hash(self):
  # Simulated compiler outcome; production controller and real owned files.
  with tempfile.TemporaryDirectory() as name:
   root=Path(name);source=root/'Input.swift';source.write_bytes(b'original');calls=[]
   class RacingSession(ComponentSession):
    restore=False
    def read_source(self):
     data=super().read_source()
     if self.restore and data==b'changed':self.source.write_bytes(b'original');self.restore=False
     return data
   session=RacingSession(source,root/'work',{})
   def fake_build(data,selected,**kwargs):
    calls.append(data)
    if len(calls)==1:source.write_bytes(b'changed');session.restore=True
    return b'owned-test-module',dict(state='passed',source_sha256=hashlib.sha256(data).hexdigest(),module_sha256='a'*64,pixel_sha256='b'*64)
   try:
    with patch.object(compiler,'build',fake_build):
     session.start();deadline=time.monotonic()+1.5
     while session.state['state']!='ready' and time.monotonic()<deadline:time.sleep(.02)
     self.assertEqual(session.state['state'],'ready');self.assertEqual(calls,[b'original',b'original'])
     self.assertEqual(session.attempts[0]['state'],'stale-discard')
   finally:session.close()
if __name__=='__main__':unittest.main()
