import fs from 'node:fs';
import crypto from 'node:crypto';
const bytes=fs.readFileSync(process.argv[2]),module=await WebAssembly.compile(bytes);
const assert=(value,message)=>{if(!value)throw Error(message);};
assert(WebAssembly.Module.imports(module).length===0,'Unexpected host imports');
const names=['memory',...['pixels','capacity','width','height','render','event','value','revision','sequence','pressed'].map(n=>'canvas_'+n)].sort();
assert(JSON.stringify(WebAssembly.Module.exports(module).map(e=>e.name).sort())===JSON.stringify(names),'Unexpected exports');
const fresh=async()=>(await WebAssembly.instantiate(module,{})).exports;
const snap=e=>({value:e.canvas_value(),revision:e.canvas_revision(),sequence:e.canvas_sequence()>>>0,pressed:e.canvas_pressed()});
const sha=data=>crypto.createHash('sha256').update(data).digest('hex');
const pixels=e=>new Uint8Array(e.memory.buffer,e.canvas_pixels(),16384);
const frames=[];
function render(e,stride){
 assert(e.memory.buffer.byteLength===131072&&e.canvas_capacity()===16384&&e.canvas_width()===48&&e.canvas_height()===40,'Unexpected geometry/memory');
 const raw=pixels(e);raw.fill(0xc3);assert(e.canvas_render(stride)===stride*40,'Render extent');
 const expected=new Uint8Array(16384).fill(0xc3),value=e.canvas_value();
 for(let y=0;y<40;y++){for(let x=0;x<48;x++){const inside=x>=8&&x<40&&y>=8&&y<32,at=y*stride+x*4;expected.set(inside?(value?[0,255,0,255]:[0,0,255,255]):[0,0,0,0],at);}expected.fill(0xa5,y*stride+192,(y+1)*stride);}
 assert(Buffer.from(raw).equals(Buffer.from(expected)),'Complete pixel allocation differs');
 for(const invalid of [0,191,257,0xffffffff]){const before=Buffer.from(raw);assert(e.canvas_render(invalid)===0&&before.equals(Buffer.from(raw)),'Invalid render wrote pixels');}
 const row={value,stride,allocation_sha256:sha(raw)};frames.push(row);return row;
}
const trace=[];
function event(e,kind,serial,revision,x,y,code){const before=snap(e),raw=Buffer.from(pixels(e)),result=e.canvas_event(kind,serial,revision,x,y);assert(result===code,'Unexpected event result '+JSON.stringify({kind,serial,revision,x,y,result,code}));if(code<0)assert(JSON.stringify(snap(e))===JSON.stringify(before)&&raw.equals(Buffer.from(pixels(e))),'Rejected event mutated state or memory');trace.push({kind,serial,expected_revision:revision,x:Number.isFinite(x)?x:String(x),y:Number.isFinite(y)?y:String(y),result,...snap(e)});}
const a=await fresh(),blue=render(a,192);event(a,1,1,0,8,8,0);assert(a.canvas_pressed()===1,'Down capture');event(a,2,2,0,8,8,1);assert(a.canvas_value()===1&&a.canvas_revision()===1&&a.canvas_pressed()===0,'Activation');event(a,2,3,1,10,10,0);assert(a.canvas_value()===1,'Unarmed second up toggled');const green=render(a,192);assert(blue.allocation_sha256!==green.allocation_sha256,'Action did not change pixels');render(a,208);render(a,256);
const b=await fresh();assert(b.canvas_value()===0&&a.canvas_value()===1,'Instances share state');render(b,192);
event(b,2,1,0,10,10,0);event(b,1,2,0,7.99,10,0);event(b,2,3,0,10,10,0);event(b,1,4,0,10,10,0);event(b,2,5,0,40,10,0);event(b,1,6,0,10,10,0);event(b,3,7,0,0,0,0);event(b,2,8,0,10,10,0);assert(b.canvas_value()===0&&b.canvas_revision()===0,'Cancellation/no-arm activation');
const c=await fresh();event(c,1,1,0,10,10,0);event(c,0,2,0,10,10,-1);
for(const point of [[NaN,10],[Infinity,10],[-Infinity,10],[10,NaN],[10,Infinity]])event(c,2,2,0,...point,-2);
event(c,2,2,9,10,10,-3);event(c,2,1,0,10,10,-4);event(c,2,0,0,10,10,-4);event(c,2,2,0,10,10,1);render(c,192);event(c,1,3,0,10,10,-3);event(c,1,3,1,10,10,0);event(c,2,4,1,10,10,1);assert(c.canvas_value()===0&&c.canvas_revision()===2,'Second action');assert(render(c,192).allocation_sha256===blue.allocation_sha256,'Pixel restoration');
let boundaries=0;for(const [x,y,inside] of [[8,8,true],[39.999,31.999,true],[40,8,false],[8,32,false],[7.999,8,false],[8,7.999,false],[-1,-1,false]]){const e=await fresh();event(e,1,1,0,x,y,0);event(e,2,2,0,x,y,inside?1:0);assert(e.canvas_value()===(inside?1:0),'Boundary hit');boundaries++;}
const repeated=await fresh();event(repeated,1,1,0,10,10,0);event(repeated,1,2,0,0,0,0);event(repeated,2,3,0,10,10,0);event(repeated,1,4,0,10,10,0);event(repeated,1,5,0,10,10,0);event(repeated,2,6,0,10,10,1);assert(repeated.canvas_value()===1,'Repeated down capture');
const exhausted=await fresh();event(exhausted,1,0xffffffff,0,10,10,0);event(exhausted,2,0,0,10,10,-4);assert(snap(exhausted).sequence===0xffffffff,'Unsigned ABI sequence');const again=await fresh();assert(JSON.stringify(snap(again))===JSON.stringify({value:0,revision:0,sequence:0,pressed:0}),'New instance lifetime reset');
let growRejected=false;try{a.memory.grow(1);}catch{growRejected=true;}assert(growRejected&&a.memory.buffer.byteLength===131072,'Memory bound');
console.log(JSON.stringify({state:'passed',classification:'actual Embedded Swift WASM pointer/state and complete pixel execution',module_sha256:sha(bytes),imports:0,memory_bytes:131072,allocation_bytes:16384,frames,trace,boundary_cases:boundaries,independent_instances:true,new_instance_resets:true,memory_growth_rejected:true,invalid_render_no_write_per_frame:4,revision_exhaustion_exercised:false,browser_events_tested:false,swiftui_qualified:false,private_input_protocol_qualified:false}));
