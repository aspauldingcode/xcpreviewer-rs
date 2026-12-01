"""Synthetic Catalyst command/receipt controls; actual native/browser evidence is separate."""
from pathlib import Path
import json,plistlib,tempfile,unittest
from unittest.mock import patch
from catalyst_capture import capture

class Tests(unittest.TestCase):
    def run_capture(self,*,sdk_version='27.2',platform='MACCATALYST',nonce='owned',bad_extent=False):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);sdk=root/'sdk';sdk.mkdir();(sdk/'SDKSettings.json').write_text(json.dumps({'SupportedTargets':{'iosmac':{}}}))
            source=root/'Source.swift';source.write_text('owned source');work=root/'work';work.mkdir();calls=[]
            def command(args,**kwargs):
                calls.append(args)
                if '--show-sdk-path' in args:return str(sdk).encode()
                if '--show-sdk-version' in args:return sdk_version.encode()
                if 'vtool' in args:return ('platform '+platform+'\nminos 27.0\n').encode()
                if 'swiftc' in args:
                    self.assertIn('5',args);self.assertIn('MainActor',args)
                    self.assertTrue(any('-apple-ios27.0-macabi' in x for x in args));return b''
                (work/'receipt.json').write_text(json.dumps({'nonce':nonce,'phase':'captured','drawSucceeded':True,'scheme':'dark','pointWidth':64,'pointHeight':64,'scale':1,'idiom':1,'safeAreaTop':41,'safeAreaBottom':0}))
                (work/'capture.bplist').write_bytes(plistlib.dumps({'bitmapDescription':{'width':65 if bad_extent else 64,'height':64,'data':bytes(64*64*4)}}));return b''
            with patch('catalyst_capture.secrets.token_hex',return_value='owned'):
                if sdk_version=='26.0':
                    with self.assertRaisesRegex(ValueError,'SDK27'):capture(command,source,[],'RootView',work,64,64,'dark',1)
                elif platform!='MACCATALYST':
                    with self.assertRaisesRegex(ValueError,'platform'):capture(command,source,[],'RootView',work,64,64,'dark',1,swift_version='5',default_isolation='MainActor')
                elif nonce!='owned':
                    with self.assertRaisesRegex(ValueError,'receipt mismatch'):capture(command,source,[],'RootView',work,64,64,'dark',1,swift_version='5',default_isolation='MainActor')
                elif bad_extent:
                    with self.assertRaisesRegex(ValueError,'backing extent'):capture(command,source,[],'RootView',work,64,64,'dark',1,swift_version='5',default_isolation='MainActor')
                else:
                    data,receipt=capture(command,source,[],'RootView',work,64,64,'dark',1,swift_version='5',default_isolation='MainActor')
                    self.assertEqual(receipt['runtime_idiom'],1);self.assertEqual(receipt['native_backing_width'],64)
            self.assertFalse(any('devicectl' in args or 'codesign' in args for args in calls))
    def test_public_catalyst_commands_and_language_flags(self):self.run_capture()
    def test_old_sdk_rejected_before_compile(self):self.run_capture(sdk_version='26.0')
    def test_simulator_platform_rejected_before_runtime(self):self.run_capture(platform='IOSSIMULATOR')
    def test_stale_receipt_rejected(self):self.run_capture(nonce='stale')
    def test_bad_backing_extent_rejected(self):self.run_capture(bad_extent=True)
