"""Synthetic early admission guards; physical runtime evidence is separate."""
from pathlib import Path
import json,tempfile,unittest
from ios_capture import capture

class Tests(unittest.TestCase):
    def guard(self,reality,os_version,message,developer='enabled'):
        calls=[]
        with tempfile.TemporaryDirectory() as tmp:
            def command(args,**kwargs):
                calls.append(args)
                Path(args[args.index('--json-output')+1]).write_text(json.dumps({'result':{'hardwareProperties':{'reality':reality,'platform':'iOS'},'deviceProperties':{'osVersionNumber':os_version,'developerModeStatus':developer}}}))
                return b''
            with self.assertRaisesRegex(ValueError,message):capture(command,None,[],'makePreview',Path(tmp),'owned-device','light',2)
        self.assertEqual(len(calls),1) # No compiler, signing, install or launch.
    def test_simulator_rejected(self):self.guard('simulated','27.2','physical iOS')
    def test_disabled_developer_mode_rejected(self):self.guard('physical','27.2','developer mode',developer='disabled')
    def test_old_os_rejected(self):self.guard('physical','26.4','iOS27')

if __name__=='__main__':unittest.main()
