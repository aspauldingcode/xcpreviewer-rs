#!/usr/bin/env python3
"""Owned browser integration fixture: real portable Session, native routes unavailable."""
import argparse,hashlib,json,os,secrets,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
import server as canvas
from project import resolve_source
ASSETS=ROOT/'tools/re/fixtures/portable-padding-browser'
DENIED={'/api/input','/api/capture-current','/api/recapture','/capture-worker.js','/canvas-frame.wasm'}
IMPORTED=bytes.fromhex('0061736d0100000001040160000002090103656e7601780000')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--work',type=Path,required=True);parser.add_argument('--port',type=int,default=0);args=parser.parse_args()
    root=args.work.resolve();root.mkdir(parents=True,exist_ok=False)
    clang,ld=canvas.find_llvm();node=__import__('shutil').which('node')
    original=(ROOT/'examples/canvas-primary.swift').read_text().replace('width: 64, height: 48','width: 17, height: 9').replace('opacity: 0.5','opacity: 1.0').replace('opacity: 0.25','opacity: 1.0')+'.padding(3)\n'
    source=root/'Primary.swift';source.write_text(original);manifest=root/'libre-canvas.json';manifest.write_text(json.dumps(dict(schema_version=1,name='Owned WASM browser fixture',backend='portable-subset',source=source.name)))
    marker=root/'native-command';bins=root/'bin';bins.mkdir();shim=bins/'xcrun';shim.write_text('#!/bin/sh\nprintf invoked > "'+str(marker)+'"\nexit 97\n');shim.chmod(0o700)
    os.environ['PATH']=str(bins);os.environ.pop('SDKROOT',None);os.environ.pop('DEVELOPER_DIR',None)
    audit=dict(native_controller_calls=0,native_host_calls=0,denied_requests=[],portable_worker_gets=0,completed=None)
    def forbidden_controller(*a,**k):audit['native_controller_calls']+=1;raise RuntimeError('Native controller forbidden in this fixture')
    def forbidden_host(*a,**k):audit['native_host_calls']+=1;raise RuntimeError('Native host forbidden in this fixture')
    canvas.native_controller=forbidden_controller;canvas.NativeHost=forbidden_host
    primary,extras,project=resolve_source(root,None);session=canvas.Session(primary,root/'work',project=project,clang=clang,wasm_ld=ld,node=node,read_only=True)
    key=secrets.token_hex(24);saved=None
    class Handler(canvas.Handler):
        def deny(self):
            audit['denied_requests'].append(dict(method=self.command,path=self.path));self.reply(403,dict(error='Native route unavailable in WASM fixture'))
        def do_GET(self):
            if not self.valid_host():self.reply(403,dict(error='Local host mismatch'));return
            if self.path in DENIED:self.deny();return
            if self.path=='/fixture/audit':self.reply(200,{**audit,'native_command_attempted':marker.exists()});return
            if self.path=='/fixture/':self.reply(200,(ASSETS/'index.html').read_bytes(),'text/html; charset=utf-8');return
            if self.path=='/fixture/check.js':self.reply(200,(ASSETS/'check.js').read_text().replace('__FIXTURE_KEY__',key).encode(),'text/javascript; charset=utf-8');return
            if self.path=='/preview-worker.js':audit['portable_worker_gets']+=1
            super().do_GET()
        def do_POST(self):
            nonlocal saved
            if self.path in DENIED:self.deny();return
            if not self.path.startswith('/fixture/'):super().do_POST();return
            if not self.valid_host() or self.headers.get('Origin')!='http://'+self.server.authority or self.headers.get('X-Fixture-Key')!=key:
                self.reply(403,dict(error='Fixture authorization required'));return
            if audit['completed'] is not None:self.reply(409,dict(error='Completed fixture sealed; source preserved'));return
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=16384:raise ValueError('Bounded fixture request required')
                value=json.loads(self.rfile.read(length))
                if self.path=='/fixture/source':
                    phase=value['phase']
                    if phase not in ['changed','invalid','restore']:raise ValueError('Unknown fixture phase')
                    text=original.replace('.padding(3)','.padding(8)' if phase=='changed' else '.padding(-1)') if phase!='restore' else original
                    source.write_text(text);self.reply(200,dict(source_sha256=hashlib.sha256(text.encode()).hexdigest()));return
                if self.path=='/fixture/import':
                    with session.lock:
                        saved=dict(session.state['frame']);digest=hashlib.sha256(IMPORTED).hexdigest();session.blobs[digest]=IMPORTED
                        session.state.update(frame=dict(saved,sha256=digest),revision=session.state['revision']+1)
                    self.reply(200,dict(module_sha256=digest));return
                if self.path=='/fixture/restore-frame':
                    if saved is None:raise ValueError('No retained frame')
                    with session.lock:session.state.update(frame=saved,revision=session.state['revision']+1)
                    self.reply(200,dict(ok=True));return
                if self.path=='/fixture/complete':
                    if source.read_text()!=original or marker.exists() or audit['native_controller_calls'] or audit['native_host_calls']:raise ValueError('Fixture cleanup/admission failure')
                    audit['completed']=value;self.reply(200,dict(ok=True));return
                self.reply(404,dict(error='Unknown fixture route'))
            except (OSError,ValueError,KeyError,TypeError) as error:self.reply(400,dict(error=str(error)))
    http=canvas.make_server(session,args.port);http.RequestHandlerClass=Handler;session.start()
    print(json.dumps(dict(url='http://'+http.authority+'/fixture/',pid=os.getpid(),source=str(source))),flush=True)
    try:http.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        http.server_close();session.close();(root/'fixture-final.json').write_text(json.dumps({**audit,'native_command_attempted':marker.exists(),'watcher_alive':session.thread.is_alive()},indent=2)+'\n')

if __name__=='__main__':main()
