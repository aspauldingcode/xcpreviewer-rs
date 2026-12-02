// Original component transport. Application state, hit testing and pixels belong to WASM.
let current;
const names=['memory',...['pixels','capacity','width','height','render','event','value','revision','sequence','pressed'].map(n=>'canvas_'+n)].sort();
const assert=(v,m)=>{if(!v)throw Error(m);};
const hash=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
function frame(e){
  assert(e.memory.buffer.byteLength===131072&&e.canvas_capacity()===16384&&e.canvas_width()===48&&e.canvas_height()===40,'Component geometry/memory mismatch');
  const at=e.canvas_pixels()>>>0;
  assert(at+16384<=e.memory.buffer.byteLength,'Pixel allocation outside memory');
  assert(e.canvas_render(192)===7680,'Component render failed');
  const pixels=new Uint8Array(e.memory.buffer,at,7680).slice();
  return {pixels,scheme:typeof e.canvas_scheme==='function'?e.canvas_scheme():undefined,value:e.canvas_value()>>>0,revision:e.canvas_revision()>>>0,sequence:e.canvas_sequence()>>>0,pressed:e.canvas_pressed()>>>0};
}
function appearance(e,scheme){
 assert(['light','dark'].includes(scheme),'Invalid appearance');
 assert(typeof e.canvas_set_scheme==='function','No appearance capability');
 const mode=scheme==='dark'?1:0;assert(e.canvas_set_scheme(mode)===0&&e.canvas_scheme()===mode,'WASM appearance rejected');
}
let queue=Promise.resolve();
self.onmessage=({data})=>{queue=queue.then(()=>dispatch(data));};
async function dispatch(data){
  try{
    if(data.type==='load'){
      const bytes=data.bytes;
      assert(bytes instanceof ArrayBuffer&&bytes.byteLength>0&&bytes.byteLength<=1048576,'Invalid component bytes');
      assert(await hash(bytes)===data.sha256,'Component hash mismatch');
      const module=await WebAssembly.compile(bytes);
      assert(WebAssembly.Module.imports(module).length===0,'Component host imports forbidden');
      const exports=JSON.stringify(WebAssembly.Module.exports(module).map(e=>e.name).sort());
      assert(exports===JSON.stringify(names)||exports===JSON.stringify([...names,'canvas_set_scheme','canvas_scheme'].sort()),'Component export mismatch');
      const candidate=(await WebAssembly.instantiate(module,{})).exports;
      if(typeof candidate.canvas_set_scheme==='function')appearance(candidate,data.scheme===undefined?'light':data.scheme);
      const result=frame(candidate);current=candidate;
      self.postMessage({id:data.id,ok:true,...result},[result.pixels.buffer]);return;
    }
    assert(current,'Component not loaded');
    if(data.type==='appearance'){appearance(current,data.scheme);const result=frame(current);self.postMessage({id:data.id,ok:true,...result},[result.pixels.buffer]);return;}
    assert(data.type==='pointer','Unknown transport request');
    const sequence=(current.canvas_sequence()>>>0)+1;
    assert(sequence<=0xffffffff,'Sequence exhausted; create a new instance');
    const code=current.canvas_event(data.kind,sequence,current.canvas_revision()>>>0,data.x,data.y);
    assert(code>=0,'WASM event rejected: '+code);
    const result=frame(current);
    self.postMessage({id:data.id,ok:true,code,...result},[result.pixels.buffer]);
  }catch(error){self.postMessage({id:data.id,ok:false,error:String(error.message||error)});}
}
