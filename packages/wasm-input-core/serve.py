#!/usr/bin/env python3
"""Serve only a verified original WASM component and its thin browser transport."""
import argparse,hashlib,json,os
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
ASSETS=Path(__file__).resolve().parent/'browser'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--port',type=int,default=0);a=p.parse_args()
    manifest=(a.bundle/'manifest.json').read_bytes();meta=json.loads(manifest);module=(a.bundle/'input.wasm').read_bytes()
    if len(module)>1048576 or meta.get('sha256')!=hashlib.sha256(module).hexdigest() or meta.get('component')!='original-swift-input':raise ValueError('Verified component bundle required')
    routes={'/':('text/html', (ASSETS/'index.html').read_bytes()),'/manifest.json':('application/json',manifest),'/input.wasm':('application/wasm',module)}
    for name in ['worker.js','app.js','controls.js','controls.html']:routes['/'+name]=('text/javascript' if name.endswith('.js') else 'text/html',(ASSETS/name).read_bytes())
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get('Host')!='127.0.0.1:'+str(self.server.server_port):self.send_error(403);return
            if self.path not in routes:self.send_error(404);return
            mime,data=routes[self.path];self.send_response(200);self.send_header('Content-Type',mime+'; charset=utf-8' if mime.startswith('text/') else mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; connect-src 'self'; style-src 'unsafe-inline'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'");self.end_headers();self.wfile.write(data)
        def log_message(self,*args):pass
    server=HTTPServer(('127.0.0.1',a.port),Handler)
    print(json.dumps(dict(url='http://127.0.0.1:'+str(server.server_port)+'/',pid=os.getpid(),module_sha256=meta['sha256'])),flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
