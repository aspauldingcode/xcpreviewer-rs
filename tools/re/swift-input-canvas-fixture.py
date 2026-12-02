#!/usr/bin/env python3
"""Pinned original Swift component through the actual Canvas browser client; no native runtime."""
import argparse,hashlib,json,os,sys,threading
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
import server as canvas
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--controls',action='store_true',help='Enable explicit disposable artifact failure controls');p.add_argument('--bundle',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--port',type=int,default=0);a=p.parse_args()
    a.work.mkdir(parents=True,exist_ok=False)
    manifest=json.loads((a.bundle/'manifest.json').read_text());data=(a.bundle/'input.wasm').read_bytes();source=(ROOT/'packages/wasm-input-core/Input.swift').read_bytes()
    if len(data)>1048576 or manifest['sha256']!=hashlib.sha256(data).hexdigest() or manifest['source_sha256']!=hashlib.sha256(source).hexdigest():raise ValueError('Exact original component build/source required')
    receipt=json.loads((a.bundle.parent/'build.json').read_text())
    if receipt['state']!='passed' or receipt['module_sha256']!=manifest['sha256']:raise ValueError('Matching executed build receipt required')
    audit=dict(native_controller_calls=0,native_host_calls=0,native_requests=[],component_worker_gets=0)
    def forbidden(which):
        def fail(*args,**kwargs):audit[which]+=1;raise RuntimeError('Native runtime forbidden in component fixture')
        return fail
    canvas.native_controller=forbidden('native_controller_calls');canvas.NativeHost=forbidden('native_host_calls')
    class Session:
        def __init__(self):
            self.lock=threading.RLock();self.blobs={manifest['sha256']:data};self.revision=0;self.config=dict(appearance='auto',color_scheme='light',scale=2,chrome=False,device='desktop',width=48,height=40)
            self.frame=dict(kind='portable',abi='swift-input-v1',width=48,height=40,stride=192,sha256=manifest['sha256'],source_sha256=manifest['source_sha256'],pixel_sha256='b965839df481ac3cf8b5d3850fc13a86fd33d199939c6509ef26ffec72f2d2e8',title='Original Swift component')
            self.original=dict(self.frame)
        def snapshot(self):
            with self.lock:return dict(state='ready',revision=self.revision,build_ms=0,backend='portable',interactive=False,source_name='Original component · Input.swift',source=source.decode(),source_sha256=manifest['source_sha256'],source_editable=False,source_watch=False,platform=None,error=None,config=dict(self.config),devices=[dict(id='desktop',name='Original48×40 component')],execution=dict(backend='portable-subset',scaling_model='pixel-scaling',host_os=__import__('platform').system(),apple_target=None,apple_sdk_required=False),frame={**self.frame,**{k:self.config[k] for k in ['scale','chrome','color_scheme']}},can_capture_current=False,can_recapture=False)
        def configure(self,v):
            if v.get('appearance') not in ['auto','light','dark'] or v.get('color_scheme') not in ['light','dark'] or type(v.get('scale')) is not int or v['scale'] not in [1,2] or type(v.get('chrome')) is not bool or v.get('device')!='desktop':raise ValueError('Unsupported component presentation')
            with self.lock:
                self.config.update({k:v[k] for k in ['appearance','color_scheme','scale','chrome']});self.revision+=1
            return dict(ok=True)
        def refresh(self):self.revision+=1
        def save(self,*args):raise PermissionError('Pinned original component is read-only')
        def input(self,*args):raise PermissionError('No native input in WASM component fixture')
        capture_current=input;recapture=input
    session=Session();http=canvas.make_server(session,a.port)
    class Handler(canvas.Handler):
        def do_GET(self):
            if self.path in ['/capture-worker.js','/canvas-frame.wasm']:
                audit['native_requests'].append(self.path);self.reply(403,dict(error='Native asset forbidden'));return
            if self.path=='/fixture/audit':self.reply(200,audit);return
            if self.path=='/swift-input-worker.js':audit['component_worker_gets']+=1
            super().do_GET()
        def do_POST(self):
            if self.path in ['/api/input','/api/capture-current','/api/recapture']:
                audit['native_requests'].append(self.path);self.reply(403,dict(error='Native route forbidden'));return
            if self.path=='/fixture/module':
                if not a.controls:self.reply(403,dict(error='Fixture mutation controls disabled'));return
                if not self.valid_host() or self.headers.get('Origin')!='http://'+self.server.authority or self.headers.get('X-Canvas-Token')!=self.server.token:self.reply(403,dict(error='Local authorization required'));return
                try:
                    length=int(self.headers.get('Content-Length','0'))
                    if not 0<length<1024:raise ValueError('Bounded request required')
                    value=json.loads(self.rfile.read(length));mode=value['mode']
                    with session.lock:
                        if mode=='restore':session.frame=dict(session.original)
                        elif mode=='import':
                            bad=bytes.fromhex('0061736d0100000001040160000002090103656e7601780000');digest=hashlib.sha256(bad).hexdigest();session.blobs[digest]=bad;session.frame={**session.original,'sha256':digest}
                        elif mode=='pixels':session.frame={**session.original,'pixel_sha256':'0'*64}
                        else:raise ValueError('Unknown control')
                        session.revision+=1
                    self.reply(200,dict(ok=True));return
                except (ValueError,KeyError,TypeError) as error:self.reply(400,dict(error=str(error)));return
            super().do_POST()
    http.RequestHandlerClass=Handler
    print(json.dumps(dict(url='http://'+http.authority,pid=os.getpid(),module_sha256=manifest['sha256'])),flush=True)
    try:http.serve_forever()
    except KeyboardInterrupt:pass
    finally:http.server_close();(a.work/'final-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
if __name__=='__main__':main()
