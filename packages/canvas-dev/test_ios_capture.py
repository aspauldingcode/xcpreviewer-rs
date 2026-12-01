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
    def run_capture(self,wrong_process=False,inactive=False,native_error=False):
        from ios_capture import recapture
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);calls=[]
            context=dict(device='owned',bundle='owned.bundle',build='build',process='process',scale=1,receipt={'native_backing_width':2,'native_backing_height':2})
            def command(args,**kwargs):
                calls.append(args)
                self.assertGreaterEqual(int(args[args.index('--timeout')+1]),5)
                if 'to' in args:
                    self.assertEqual(Path(args[args.index('--source')+1]).name,'capture-request.json')
                    self.assertEqual(args[args.index('--destination')+1],'Documents/LibreCanvasCapture')
                if 'from' in args:
                    source=args[args.index('--source')+1];destination=Path(args[args.index('--destination')+1])
                    if source.endswith('.json'):
                        request=json.loads((root/'capture-request.json').read_text())
                        destination.write_text(json.dumps({'build':'build','process':'wrong' if wrong_process else 'process','request':'frame-'+request['id']+'.png','applicationState':1 if inactive else 0,'drawSucceeded':True,'captureError':'incompleteDraw' if native_error else None}))
                    else:Image.new('RGBA',(2,2),'red').save(destination)
                return b''
            if wrong_process:
                with self.assertRaisesRegex(RuntimeError,'identity changed'):recapture(command,context,root)
            elif native_error:
                with self.assertRaisesRegex(RuntimeError,'Native iOS capture failed'):recapture(command,context,root)
            elif inactive:
                with self.assertRaisesRegex(RuntimeError,'not active'):recapture(command,context,root)
            else:
                import plistlib
                data=recapture(command,context,root);bitmap=plistlib.loads(data)['bitmapDescription']
                self.assertEqual((bitmap['width'],bitmap['height']),(2,2))
            self.assertFalse(any('install' in c or '--terminate-existing' in c or 'swiftc' in c for c in calls))
    def test_recapture_without_rebuild(self):self.run_capture()
    def test_native_error_receipt_rejected(self):self.run_capture(native_error=True)
    def test_inactive_capture_rejected(self):self.run_capture(inactive=True)
    def test_restarted_process_rejected(self):self.run_capture(wrong_process=True)

class RecapturePollingTests(unittest.TestCase):
    """Synthetic CLI failures; no device or native producer is exercised."""
    def poll_failure(self, message, clock, expected_attempts):
        from unittest.mock import patch
        from ios_capture import recapture
        calls=[]
        context=dict(device='owned',bundle='owned.bundle',build='build',process='process',scale=2,receipt={})
        with tempfile.TemporaryDirectory() as tmp:
            def command(args,**kwargs):
                if 'from' in args:
                    calls.append(args)
                    source=args[args.index('--source')+1]
                    raise RuntimeError(message.format(source=source))
                return b''
            with patch('ios_capture.time.monotonic',side_effect=clock),patch('ios_capture.time.sleep') as sleep:
                with self.assertRaises(RuntimeError):recapture(command,context,tmp)
            self.assertEqual(len(calls),expected_attempts)
            self.assertEqual(sleep.call_count,expected_attempts-1)
    def test_expected_missing_node_stops_at_deadline(self):
        self.poll_failure('Failed to retrieve the file node for {source}: error 7000',[0,1,11],2)
    def test_unrelated_node_error_is_not_retried(self):
        self.poll_failure('Failed to retrieve the file node for Documents/other.json: error 7000',[0],1)
    def test_permission_error_is_not_retried(self):
        self.poll_failure('Permission denied',[0],1)

class ColorTests(unittest.TestCase):
    def test_invalid_icc_is_controlled_error(self):
        from PIL import Image
        from ios_capture import decode_png
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'invalid.png';Image.new('RGBA',(2,2),'red').save(path,icc_profile=b'invalid profile')
            with self.assertRaisesRegex(ValueError,'native iOS color profile'):decode_png(path,1)
    def test_srgb_alpha_preserved(self):
        from PIL import Image,ImageCms
        from ios_capture import decode_png
        import plistlib
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'color.png';profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
            Image.new('RGBA',(2,2),(255,0,0,128)).save(path,icc_profile=profile)
            data,_,_=decode_png(path,1);self.assertEqual(plistlib.loads(data)['bitmapDescription']['data'][:4],bytes([0,0,128,128]))

class StartupTests(unittest.TestCase):
    def summary(self,value):
        from ios_capture import startup_summary
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'startup.json';path.write_text(json.dumps(value));return startup_summary(path,'owned-build')
    def test_current_build_scalars_only(self):
        result=self.summary({'build':'owned-build','process':'private-process','events':[{'phase':'serveEntered','applicationState':1,'foregroundScenes':0,'keyWindows':0,'private':'omitted'}]})
        self.assertEqual(result,{'phase':'serveEntered','applicationState':1,'foregroundScenes':0,'keyWindows':0})
    def test_stale_build_and_unknown_phase_rejected(self):
        self.assertIsNone(self.summary({'build':'stale','events':[{'phase':'appInit'}]}))
        self.assertIsNone(self.summary({'build':'owned-build','events':[{'phase':'unknown private text'}]}))
    def test_malformed_event_fields_not_reported(self):
        self.assertIsNone(self.summary({'build':'owned-build','events':'invalid'}))
        self.assertEqual(self.summary({'build':'owned-build','events':[{'phase':'appInit','applicationState':True,'foregroundScenes':-1,'keyWindows':1000}]}),{'phase':'appInit'})

if __name__=='__main__':unittest.main()
