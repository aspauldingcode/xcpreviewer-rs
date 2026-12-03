// Actual product transport helper + original WASM. Not trusted DOM input/native parity.
import fs from 'node:fs';import crypto from 'node:crypto';import assert from 'node:assert/strict';
import {componentPointerPacket as packet} from './app.js';
const bytes=fs.readFileSync(process.argv[2]),module=await WebAssembly.compile(bytes),sha=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(WebAssembly.Module.imports(module).length,0);
const trace=[],matrix=[];
function geometry(scale,zoom,chrome){return {width:48*scale,height:(40+(chrome?32:0))*scale,scale,chrome,rect:{left:17.25,top:-9.5,width:48*zoom,height:(40+(chrome?32:0))*zoom}};}
function client(g,x,y){const zoom=g.rect.width/48;return {clientX:g.rect.left+x*zoom,clientY:g.rect.top+(y+(g.chrome?32:0))*zoom};}
async function instance(){const e=(await WebAssembly.instantiate(module,{})).exports;assert.equal(e.memory.buffer.byteLength,131072);return e;}
const state=e=>[e.canvas_value(),e.canvas_revision(),e.canvas_sequence(),e.canvas_pressed()];
function pixels(e,value){
 assert.equal(e.canvas_render(192),7680);const actual=Buffer.from(new Uint8Array(e.memory.buffer,e.canvas_pixels(),7680));
 const expected=Buffer.alloc(7680);
 for(let y=8;y<32;y++)for(let x=8;x<40;x++)expected.set(value?[0,255,0,255]:[0,0,255,255],(y*48+x)*4);
 assert.deepEqual(actual,expected);return sha(actual);
}
function send(e,p,label,result,want){
 assert(p);const rc=e.canvas_event(p.kind,e.canvas_sequence()+1,e.canvas_revision(),p.x,p.y);assert.equal(rc,result,label);assert.deepEqual(state(e),want,label);
 trace.push({label,packet:p,result:rc,state:state(e),pixel_sha256:pixels(e,want[0])});
}
for(const scale of [1,2])for(const zoom of [.375,.5,.73,1,2,4,8])for(const chrome of [false,true]){
 const g=geometry(scale,zoom,chrome),e=await instance(),name=`${scale}/${zoom}/${chrome}`;pixels(e,0);
 if(chrome){assert.equal(packet(1,client(g,20,-16),g),null);assert.deepEqual(state(e),[0,0,0,0]);}
 for(const [x,y] of [[-1,20],[48,20],[20,-1],[20,40]])assert.equal(packet(1,client(g,x,y),g),null);
 const down=packet(1,client(g,20,20),g);assert(Math.abs(down.x-20)<1e-10&&Math.abs(down.y-20)<1e-10);
 send(e,down,name+'/down',0,[0,0,1,1]);send(e,packet(2,client(g,20,20),g),name+'/up',1,[1,1,2,0]);
 send(e,packet(1,client(g,20,20),g),name+'/down-outside-release',0,[1,1,3,1]);send(e,packet(2,client(g,49,20),g),name+'/outside-up',0,[1,1,4,0]);
 send(e,packet(1,client(g,20,20),g),name+'/down-above-release',0,[1,1,5,1]);send(e,packet(2,client(g,20,-16),g),name+'/header-or-above-up',0,[1,1,6,0]);
 send(e,packet(1,client(g,20,20),g),name+'/down-before-geometry-loss',0,[1,1,7,1]);send(e,packet(2,client(g,20,20),{...g,rect:{...g.rect,width:0}}),name+'/invalid-up-cancel',0,[1,1,8,0]);
 matrix.push({scale,zoom,chrome,final:state(e)});
}
const base=geometry(2,4,true),invalid=[
 ['zero-width',{...base,rect:{...base.rect,width:0}}],['zero-height',{...base,rect:{...base.rect,height:0}}],
 ['zero-scale',{...base,scale:0}],['unsupported-scale',{...base,scale:3}],['nonfinite-width',{...base,width:NaN}],
 ['nonfinite-height',{...base,height:Infinity}],['header-only',{...base,height:64}],['untyped-chrome',{...base,chrome:'1'}]
];
for(const [label,g] of invalid){
 const e=await instance();assert.equal(packet(1,client(base,20,20),g),null);assert.deepEqual(state(e),[0,0,0,0]);
 send(e,packet(1,client(base,20,20),base),label+'/armed',0,[0,0,1,1]);send(e,packet(2,client(base,20,20),g),label+'/cancel',0,[0,0,2,0]);
}
for(const c of [{clientX:NaN,clientY:0},{clientX:0,clientY:Infinity}]){
 assert.equal(packet(1,c,base),null);assert.deepEqual(packet(2,c,base),{type:'pointer',kind:3,x:0,y:0});
}
assert.throws(()=>packet(4,{},null),TypeError);assert.deepEqual(packet(3,{},null),{type:'pointer',kind:3,x:0,y:0});
const changed=await instance();send(changed,packet(1,client(base,20,20),base),'presentation-change/down',0,[0,0,1,1]);
const next=geometry(1,.5,false);send(changed,packet(2,client(next,20,20),next),'presentation-change/up',1,[1,1,2,0]);
console.log(JSON.stringify({state:'passed',module_sha256:sha(bytes),imports:0,matrix,trace,invalid_geometry_controls:invalid.map(x=>x[0]),scope:'Actual pure product packet mapping and WASM state/pixels; no trusted DOM capture, device masks or private input parity claim'}));
