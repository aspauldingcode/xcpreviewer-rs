"""Listener selection and real loopback HTTP authorization controls."""
import unittest
from unittest.mock import patch
import server
class Tests(unittest.TestCase):
 def test_default_stays_loopback_and_explicit_guest_bind_keeps_origin(self):
  for kwargs,host in [({},'127.0.0.1'),({'listen':'0.0.0.0'},'0.0.0.0')]:
   with self.subTest(host=host),patch.object(server.http.server,'ThreadingHTTPServer') as constructor:
    constructor.return_value.server_port=59170
    value=server.make_server(object(),59170,**kwargs)
    constructor.assert_called_once_with((host,59170),server.Handler)
    self.assertEqual(value.authority,'127.0.0.1:59170')
 def test_other_addresses_reject_before_socket(self):
  with patch.object(server.http.server,'ThreadingHTTPServer') as constructor:
   with self.assertRaises(ValueError):server.make_server(object(),listen='example.com')
   constructor.assert_not_called()
 def test_real_listener_retains_host_and_write_authorization(self):
  from http.client import HTTPConnection
  import threading
  class Session:
   def snapshot(self):return {'state':'listener-control'}
  for address in ['127.0.0.1','0.0.0.0']:
   with self.subTest(address=address):
    http=server.make_server(Session(),listen=address)
    thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
    try:
     def request(method,headers):
      connection=HTTPConnection('127.0.0.1',http.server_port,timeout=2)
      try:
       connection.request(method,'/api/session',headers=headers);response=connection.getresponse();response.read();return response.status
      finally:connection.close()
     self.assertEqual(request('GET',{'Host':http.authority}),200)
     self.assertEqual(request('GET',{'Host':'untrusted.invalid'}),403)
     self.assertEqual(request('POST',{'Host':http.authority,'Origin':'http://untrusted.invalid','X-Canvas-Token':http.token,'Content-Type':'application/json'}),403)
     self.assertEqual(request('POST',{'Host':http.authority,'Origin':'http://'+http.authority,'Content-Type':'application/json'}),403)
    finally:
     http.shutdown();http.server_close();thread.join(timeout=2)
     self.assertFalse(thread.is_alive())
