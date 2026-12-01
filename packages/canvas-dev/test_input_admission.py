"""Input/build admission controls with synthetic replies, isolated from live controllers."""
import plistlib,unittest
from unittest.mock import patch
import test_server as fixtures

class Tests(unittest.TestCase):
    def setUp(self):
        fixtures.Tests.setUp(self)
        controller=patch.object(fixtures.server,'ROOT',self.root);controller.start();self.addCleanup(controller.stop)
        self.session.start();fixtures.wait_for(lambda:self.session.snapshot()['state']=='ready')
        class Host:
            identity='owned';width=1;height=1;scale=1
            def exit_error(self):return None
            def close(self):pass
        self.session.host=Host();self.session.state['frame']['live_host_id']='owned'
    def test_building_rejected_before_native_action(self):
        self.session.state['state']='building'
        with self.assertRaisesRegex(FileExistsError,'current build'):self.session.input(dict(x=0,y=0,live_host_id='owned'))
    def test_superseded_input_reply_not_admitted(self):
        before=self.session.snapshot();data=plistlib.dumps({'bitmapDescription':{'width':1,'height':1,'data':bytes(4)}})
        def change(action,**values):
            self.session.state['generation']+=1
            return {'event_sequence':1,'events':['AXPress']},data
        self.session.host.request=change
        with self.assertRaisesRegex(FileExistsError,'during input'):self.session.input(dict(x=0,y=0,live_host_id='owned'))
        after=self.session.snapshot();self.assertEqual(after['revision'],before['revision']);self.assertEqual(after['frame'],before['frame'])
