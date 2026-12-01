"""Real isolated flock contention with a simulated Mac producer; no Apple process."""
from contextlib import contextmanager
from pathlib import Path
import threading,time,unittest
from unittest.mock import patch
import test_server as fixtures

class Tests(unittest.TestCase):
    def setUp(self):fixtures.Tests.setUp(self)
    @contextmanager
    def held(self):
        entered=threading.Event();release=threading.Event();errors=[]
        def own():
            try:
                with fixtures.server.native_controller():
                    entered.set();release.wait(2)
            except Exception as error:errors.append(error);entered.set()
        thread=threading.Thread(target=own);thread.start()
        try:
            self.assertTrue(entered.wait(1));self.assertEqual(errors,[])
            yield release
        finally:
            release.set();thread.join(2);self.assertFalse(thread.is_alive())
    def test_mac_build_waits_for_short_capture_lock(self):
        server=fixtures.server;self.session.factory='makePreview'
        text='import SwiftUI\n@MainActor func makePreview() -> some View { Color.red }\n'
        payload=b'owned synthetic frame';calls=[]
        def command(args,**kwargs):
            self.assertTrue(release.is_set());calls.append(args)
            Path(args[args.index('--output')+1]).write_bytes(payload)
            return dict(payload_sha256=server.sha(payload),producer='synthetic-owned-producer',compiler_version='synthetic',sdk_version='27.2',source_sha256=server.sha(text.encode()))
        self.session.command=command
        with patch.object(server,'ROOT',self.root),self.held() as release:
            timer=threading.Timer(.1,release.set);timer.start()
            try:frame,data=server.Session.build(self.session,text,server.sha(text.encode()))
            finally:timer.cancel();timer.join()
        self.assertEqual(data,payload);self.assertEqual(len(calls),1)
        self.assertEqual(frame['producer'],'synthetic-owned-producer')
    def test_default_lock_is_nonblocking(self):
        server=fixtures.server
        with patch.object(server,'ROOT',self.root),self.held():
            with self.assertRaisesRegex(RuntimeError,'controller busy'):
                with server.native_controller():self.fail('Entered occupied controller')
    def test_wait_deadline_retains_exclusive_owner(self):
        server=fixtures.server
        with patch.object(server,'ROOT',self.root),self.held() as release:
            start=time.monotonic()
            with self.assertRaisesRegex(RuntimeError,'controller busy'):
                with server.native_controller(wait_seconds=.05):self.fail('Entered occupied controller')
            self.assertGreaterEqual(time.monotonic()-start,.05)
            self.assertFalse(release.is_set())
    def test_invalid_wait_rejected_before_locking(self):
        for value in [-1,10,float('inf'),float('nan'),None,True]:
            with self.subTest(value=value),self.assertRaises(ValueError):
                with fixtures.server.native_controller(wait_seconds=value):self.fail('Invalid wait admitted')
    def test_shutdown_cancels_wait_without_releasing_owner(self):
        server=fixtures.server;cancelled=threading.Event()
        with patch.object(server,'ROOT',self.root),self.held() as release:
            timer=threading.Timer(.05,cancelled.set);timer.start();start=time.monotonic()
            try:
                with self.assertRaisesRegex(RuntimeError,'wait cancelled'):
                    with server.native_controller(wait_seconds=9,cancelled=cancelled):self.fail('Entered occupied controller')
            finally:timer.cancel();timer.join()
            self.assertLess(time.monotonic()-start,1)
            self.assertFalse(release.is_set())
