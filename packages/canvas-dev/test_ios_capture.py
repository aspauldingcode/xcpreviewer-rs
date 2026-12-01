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


class RecaptureTests(unittest.TestCase):
    def run_capture(self,wrong_process=False):
        from ios_capture import recapture
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);calls=[]
            context=dict(device='owned',bundle='owned.bundle',build='build',process='process',scale=1,receipt={'native_backing_width':2,'native_backing_height':2})
            def command(args,**kwargs):
                calls.append(args)
                if 'from' in args:
                    source=args[args.index('--source')+1];destination=Path(args[args.index('--destination')+1])
                    if source.endswith('.json'):
                        request=json.loads((root/'request.json').read_text())
                        destination.write_text(json.dumps({'build':'build','process':'wrong' if wrong_process else 'process','request':'frame-'+request['id']+'.png'}))
                    else:Image.new('RGBA',(2,2),'red').save(destination)
                return b''
            if wrong_process:
                with self.assertRaisesRegex(RuntimeError,'identity changed'):recapture(command,context,root)
            else:
                import plistlib
                data=recapture(command,context,root);bitmap=plistlib.loads(data)['bitmapDescription']
                self.assertEqual((bitmap['width'],bitmap['height']),(2,2))
            self.assertFalse(any('install' in c or '--terminate-existing' in c or 'swiftc' in c for c in calls))
    def test_recapture_without_rebuild(self):self.run_capture()
    def test_restarted_process_rejected(self):self.run_capture(wrong_process=True)

if __name__=='__main__':unittest.main()
