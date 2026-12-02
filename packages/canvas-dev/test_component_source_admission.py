import os,sys,tempfile,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
class SourceAdmission(unittest.TestCase):
 def test_cli_rejects_fifo_before_build(self):
  with tempfile.TemporaryDirectory() as name:
   root=Path(name);fifo=root/'Input.swift';os.mkfifo(fifo)
   result=subprocess.run([sys.executable,str(ROOT/'packages/wasm-input-core/build.py'),str(fifo),'--bundle-out',str(root/'bundle')],capture_output=True,text=True,timeout=1)
   self.assertNotEqual(result.returncode,0);self.assertIn('regular file',result.stderr);self.assertFalse((root/'bundle').exists())
if __name__=='__main__':unittest.main()
