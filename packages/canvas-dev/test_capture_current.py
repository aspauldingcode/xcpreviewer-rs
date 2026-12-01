"""Mac capture admission with synthetic host replies; native evidence is separate."""
import plistlib
import unittest
from unittest.mock import patch
import test_server as fixtures

class Tests(unittest.TestCase):
    def setUp(self):
        fixtures.Tests.setUp(self)
        controller=patch.object(fixtures.server,'ROOT',self.root);controller.start();self.addCleanup(controller.stop)
    def ready(self):
        self.session.start();fixtures.wait_for(lambda:self.session.snapshot()['state']=='ready')
        class Host:
            identity='owned';width=1;height=1;scale=1
            def exit_error(self):return None
            def close(self):pass
        self.session.host=Host()
        self.session.state['frame']['live_host_id']='owned'
        before=self.session.snapshot()
        return before,dict(live_host_id='owned',expected_frame_sha256=before['frame']['sha256'])
    def test_capture_without_events_and_without_rebuild(self):
        before,value=self.ready();calls=[]
        data=plistlib.dumps({'bitmapDescription':{'width':1,'height':1,'data':b'\0\0\0\xff'}})
        self.session.host.request=lambda action:(calls.append(action) or ({'events':[],'event_sequence':0},data))
        result=self.session.capture_current(value);after=self.session.snapshot()
        self.assertEqual(calls,['capture']);self.assertEqual(result['events'],[])
        self.assertEqual(after['generation'],before['generation']);self.assertEqual(after['revision'],before['revision']+1)
        self.assertEqual(result['revision'],after['revision']);self.assertEqual(result['frame_sha256'],after['frame']['sha256'])
        self.assertEqual(after['source_sha256'],before['source_sha256']);self.assertEqual(self.session.blobs[after['frame']['sha256']],data)
    def test_stale_capture_rejected_before_host_request(self):
        before,value=self.ready();value['expected_frame_sha256']='stale'
        with self.assertRaises(FileExistsError):self.session.capture_current(value)
        self.assertEqual(self.session.snapshot()['frame'],before['frame'])
    def test_capture_failure_retains_frame(self):
        before,value=self.ready()
        def fail(action):raise RuntimeError('owned capture failure')
        self.session.host.request=fail
        with self.assertRaisesRegex(RuntimeError,'owned capture failure'):self.session.capture_current(value)
        after=self.session.snapshot();self.assertEqual(after['frame'],before['frame'])
        self.assertEqual(after['revision'],before['revision']);self.assertIn('owned capture failure',after['current_capture_error'])
    def test_superseded_capture_discarded(self):
        before,value=self.ready()
        data=plistlib.dumps({'bitmapDescription':{'width':1,'height':1,'data':b'\0\0\0\xff'}})
        def supersede(action):
            self.session.state['generation']+=1
            return {'events':[],'event_sequence':0},data
        self.session.host.request=supersede
        with self.assertRaises(FileExistsError):self.session.capture_current(value)
        self.assertEqual(self.session.snapshot()['frame'],before['frame'])
    def test_invalid_native_reply_retains_frame(self):
        before,value=self.ready()
        for events,width in [(['leftMouseDown'],1),([],2)]:
            with self.subTest(events=events,width=width):
                data=plistlib.dumps({'bitmapDescription':{'width':width,'height':1,'data':b'\0\0\0\xff'}})
                self.session.host.request=lambda action:({'events':events,'event_sequence':0},data)
                with self.assertRaisesRegex(ValueError,'invalid events or extent'):self.session.capture_current(value)
                self.assertEqual(self.session.snapshot()['frame'],before['frame'])
    def test_capture_keeps_current_mask_with_bounded_history(self):
        before,value=self.ready();self.session.state['frame']['screen_mask_sha256']='mask'
        self.session.blobs={'mask':b'mask',before['frame']['sha256']:b'A',**{str(n):b'old' for n in range(6)}}
        data=plistlib.dumps({'bitmapDescription':{'width':1,'height':1,'data':b'\0\0\0\xff'}})
        self.session.host.request=lambda action:({'events':[],'event_sequence':0},data)
        self.session.capture_current(value)
        self.assertIn('mask',self.session.blobs);self.assertEqual(len(self.session.blobs),8)
        self.assertEqual(self.session.blobs[self.session.snapshot()['frame']['sha256']],data)
    def test_invalid_sequence_rejected_before_frame_admission(self):
        before,value=self.ready()
        data=plistlib.dumps({'bitmapDescription':{'width':1,'height':1,'data':b'\0\0\0\xff'}})
        self.session.host.request=lambda action:({'events':[],'event_sequence':None},data)
        with self.assertRaises(ValueError):self.session.capture_current(value)
        after=self.session.snapshot();self.assertEqual(after['frame'],before['frame'])
        self.assertEqual(after['revision'],before['revision'])
