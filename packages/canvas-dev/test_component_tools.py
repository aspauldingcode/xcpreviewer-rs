import os,sys,threading,unittest,time
from portable_toolchain import run_tool,ToolFailure
class ComponentTools(unittest.TestCase):
 def test_explicit_environment(self):
  env=dict(os.environ,CANVAS_TOOL_TEST='owned-value');env.pop('SDKROOT',None)
  self.assertEqual(run_tool([sys.executable,'-c','import os;print(os.environ["CANVAS_TOOL_TEST"])'],env=env,timeout=2),b'owned-value\n')
 def test_cancel_owned_tool(self):
  event=threading.Event();timer=threading.Timer(.15,event.set);timer.start();start=time.monotonic()
  try:
   with self.assertRaises(ToolFailure) as caught:run_tool([sys.executable,'-c','import time;time.sleep(10)'],timeout=3,cancelled=event)
   self.assertTrue(caught.exception.cleanup['root_reaped']);self.assertLess(time.monotonic()-start,2)
  finally:timer.cancel()
if __name__=='__main__':unittest.main()
