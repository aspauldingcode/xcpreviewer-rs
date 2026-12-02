"""Source-bound original Swift WASM ABI session; no native producer or framework shim."""
import collections,hashlib,importlib.util,json,os,platform,stat,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('canvas_component_build',ROOT/'packages/wasm-input-core/build.py');compiler=importlib.util.module_from_spec(spec);spec.loader.exec_module(compiler)
def sha(data):return hashlib.sha256(data).hexdigest()
class ComponentSession:
    def __init__(self,source,work,selected):
        self.source=Path(source).resolve(strict=True)
        if self.source.suffix!='.swift':raise ValueError('Select one original Swift component file')
        self.work=Path(work);self.work.mkdir(parents=True,exist_ok=False);self.tools=selected
        self.lock=threading.RLock();self.stopped=threading.Event();self.thread=None;self.force=0;self.generation=0
        self.blobs={};self.attempts=collections.deque(maxlen=100);self.config=dict(appearance='auto',color_scheme='light',scale=2,chrome=False,device='desktop',width=48,height=40)
        self.state=dict(state='starting',revision=0,build_ms=None,error=None,frame=None)
        self.read_source()
    def read_source(self):
        fd=os.open(self.source,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):raise ValueError('Component source must remain a regular file')
            data=stream.read(65537)
        if not 0<len(data)<=65536:raise ValueError('Component source must contain1–65536 UTF8 bytes')
        data.decode('utf-8');return data
    def snapshot(self):
        with self.lock:
            out=dict(self.state);out.update(component_abi='swift-input-v1',config=dict(self.config),backend='portable',interactive=False,platform=None,source_name=self.source.name,source_editable=False,source_watch=True,source_binding=dict(source_path=str(self.source)),devices=[dict(id='desktop',name='Original48×40 Swift component')],execution=dict(backend='portable-subset',scaling_model='pixel-scaling',host_os=platform.system(),apple_target=None,apple_sdk_required=False),can_capture_current=False,can_recapture=False,attempts=list(self.attempts))
            if out['frame']:out['frame']={**out['frame'],**{k:self.config[k] for k in ['scale','chrome','color_scheme']}}
        try:
            data=self.read_source();out.update(source=data.decode(),source_sha256=sha(data))
        except (OSError,ValueError,UnicodeError) as error:out.update(source=None,source_sha256=None,source_error=str(error))
        return out
    def configure(self,v):
        if v.get('appearance') not in ['auto','light','dark'] or v.get('color_scheme') not in ['light','dark'] or type(v.get('scale')) is not int or v['scale'] not in [1,2] or type(v.get('chrome')) is not bool or v.get('device')!='desktop':raise ValueError('Unsupported component presentation')
        with self.lock:self.config.update({k:v[k] for k in ['appearance','color_scheme','scale','chrome']})
        return dict(ok=True)
    def refresh(self):
        with self.lock:self.force+=1
    def save(self,*args):raise PermissionError('Read-only source binding; edit the selected original component file in your editor')
    def input(self,*args):raise PermissionError('Component input runs only in browser WASM')
    capture_current=input;recapture=input
    def start(self):
        self.thread=threading.Thread(target=self.watch,name='swift-component-watch',daemon=True);self.thread.start()
    def watch(self):
        observed=None
        while not self.stopped.is_set():
            try:
                source=self.read_source()
                with self.lock:key=(sha(source),self.force)
                if key==observed:self.stopped.wait(.15);continue
                if self.stopped.wait(.15):break
                if self.read_source()!=source:continue
                observed=key;started=time.monotonic()
                with self.lock:self.state.update(state='building',error=None)
                try:
                    data,receipt=compiler.build(source,self.tools,cancelled=self.stopped)
                    if self.stopped.is_set():break
                    if self.read_source()!=source:
                        with self.lock:self.attempts.append(dict(state='stale-discard',source_sha256=key[0]))
                        continue
                    with self.lock:
                        self.generation+=1;self.blobs[receipt['module_sha256']]=data
                        while len(self.blobs)>8:del self.blobs[next(iter(self.blobs))]
                        frame=dict(kind='portable',abi='swift-input-v1',sha256=receipt['module_sha256'],source_sha256=key[0],pixel_sha256=receipt['pixel_sha256'],width=48,height=40,stride=192,instance_generation=self.generation,title=self.source.stem)
                        self.state.update(state='ready',error=None,frame=frame,revision=self.state['revision']+1,build_ms=round((time.monotonic()-started)*1000))
                        self.attempts.append(dict(receipt,instance_generation=self.generation));self.work.joinpath('last-build.json').write_text(json.dumps(receipt,indent=2)+'\n')
                except (OSError,ValueError,RuntimeError,UnicodeError) as error:
                    if self.stopped.is_set():break
                    with self.lock:self.state.update(state='error',error=str(error)[-2400:]);self.attempts.append(dict(state='failed',source_sha256=key[0],error=str(error)[-2400:]))
            except (OSError,ValueError,UnicodeError) as error:
                observed=None
                with self.lock:self.state.update(state='error',error=str(error)[-2400:])
                self.stopped.wait(.15)
    def close(self):
        self.stopped.set()
        if self.thread:self.thread.join(3)
        if self.thread and self.thread.is_alive():raise RuntimeError('Owned component watcher cleanup exceeded3s')
        self.work.joinpath('final.json').write_text(json.dumps(dict(watcher_alive=False,attempts=list(self.attempts)),indent=2)+'\n')
