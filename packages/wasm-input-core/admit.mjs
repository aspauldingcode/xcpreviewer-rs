// Runtime ABI admission for selected original source. No fixed color/hit-test model.
import fs from 'node:fs';import crypto from 'node:crypto';
const bytes=fs.readFileSync(process.argv[2]),module=await WebAssembly.compile(bytes);
const assert=(v,m)=>{if(!v)throw Error(m);},sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const names=['memory:memory',...['pixels','capacity','width','height','render','event','value','revision','sequence','pressed'].map(n=>'canvas_'+n+':function')].sort();
assert(WebAssembly.Module.imports(module).length===0,'Host imports forbidden');
assert(JSON.stringify(WebAssembly.Module.exports(module).map(e=>e.name+':'+e.kind).sort())===JSON.stringify(names),'Component exports mismatch');
const e=(await WebAssembly.instantiate(module,{})).exports;
assert(e.memory.buffer.byteLength===131072&&e.canvas_capacity()===16384&&e.canvas_width()===48&&e.canvas_height()===40,'Component geometry/memory mismatch');
const at=e.canvas_pixels()>>>0;assert(at+16384<=131072,'Invalid allocation');
const allocation=new Uint8Array(e.memory.buffer,at,16384);allocation.fill(0xc3);
assert(e.canvas_render(192)===7680&&e.memory.buffer.byteLength===131072,'Invalid render extent');
const initial=Buffer.from(allocation),snap=()=>[e.canvas_value()>>>0,e.canvas_revision()>>>0,e.canvas_sequence()>>>0,e.canvas_pressed()>>>0];
const state=snap();assert(state[2]===0&&state[3]===0,'New instance must start unsequenced and unpressed');
assert(e.canvas_event(0,1,state[1],0,0)===-1&&JSON.stringify(state)===JSON.stringify(snap())&&initial.equals(Buffer.from(allocation)),'Invalid event changed component');
for(const stride of [0,191,257,0xffffffff])assert(e.canvas_render(stride)===0&&initial.equals(Buffer.from(allocation)),'Invalid render wrote pixels');
console.log(JSON.stringify({state:'passed',module_sha256:sha(bytes),imports:0,memory_bytes:131072,width:48,height:40,stride:192,pixel_sha256:sha(initial.subarray(0,7680)),allocation_sha256:sha(initial),initial_state:state,invalid_render_no_write:4,invalid_event_no_mutation:true,scope:'ABI admission only; no fixed source color/action model or SwiftUI qualification'}));
