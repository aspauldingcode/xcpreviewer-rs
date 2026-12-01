"""Synthetic routing controls; actual UIKit state/pixels are separately exercised."""
import json,subprocess,threading,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from catalyst_host import CatalystHost

class Tests(unittest.TestCase):
    def host(self):
        h=CatalystHost.__new__(CatalystHost);h.action_lock=threading.Lock();h.activation_sequence=0
        h.native_pid=123;h.process=SimpleNamespace(pid=456);h.executable=Path('/owned/host');h.activator=Path('/owned/activate');h.exit_error=lambda:None
        return h
    def test_ax_route_uses_only_owned_identity_and_geometry(self):
        h=self.host();result=subprocess.CompletedProcess([],0,json.dumps({'ok':True,'action':'AXPress'}).encode(),b'')
        with patch('live_host.NativeHost.request',side_effect=[({'native_pid':123,'window_width':391,'window_height':845},b'a'),({},b'frame')]),patch('catalyst_host.subprocess.run',return_value=result) as external:
            receipt,_=h.request('click',x=100,y=355)
        args=external.call_args.args[0];self.assertEqual(args,['/owned/activate','123','/owned/host','100','355','391','845']);self.assertEqual(external.call_args.kwargs['timeout'],4);self.assertEqual(receipt['events'],['AXPress'])
    def test_failed_external_activation_does_not_advance_sequence(self):
        h=self.host();result=subprocess.CompletedProcess([],2,b'',b'No activatable native control')
        with patch('live_host.NativeHost.request',side_effect=[({'native_pid':123,'window_width':391,'window_height':845},b'a'),({},b'frame')]),patch('catalyst_host.subprocess.run',return_value=result):
            with self.assertRaisesRegex(ValueError,'No activatable'):h.request('click',x=10,y=800)
        self.assertEqual(h.activation_sequence,0)
    def test_capture_dispatches_no_activation(self):
        h=self.host();h.activation_sequence=3
        with patch('live_host.NativeHost.request',return_value=({},b'frame')),patch('catalyst_host.subprocess.run') as external:
            receipt,_=h.request('capture')
        external.assert_not_called();self.assertEqual(receipt['events'],[]);self.assertEqual(receipt['event_sequence'],3)
    def test_unknown_action_rejected_before_native_request(self):
        with patch('live_host.NativeHost.request') as native:
            with self.assertRaises(ValueError):self.host().request('drag')
        native.assert_not_called()
    def test_invalid_receipt_does_not_advance_sequence(self):
        h=self.host();result=subprocess.CompletedProcess([],0,b'{"ok":true,"action":"Other"}',b'')
        with patch('live_host.NativeHost.request',return_value=({'native_pid':123,'window_width':391,'window_height':845},b'frame')),patch('catalyst_host.subprocess.run',return_value=result):
            with self.assertRaisesRegex(ValueError,'receipt mismatch'):h.request('click',x=100,y=355)
        self.assertEqual(h.activation_sequence,0)
