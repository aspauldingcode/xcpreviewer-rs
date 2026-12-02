// Independent test expectations only; runtime application logic remains in Swift WASM.
import fs from 'node:fs';import crypto from 'node:crypto';
const bytes=fs.readFileSync(process.argv[2]),module=await WebAssembly.compile(bytes),e=(await WebAssembly.instantiate(module,{})).exports;
const assert=(v,m)=>{if(!v)throw Error(m);},sha=b=>crypto.createHash('sha256').update(b).digest('hex');
assert(WebAssembly.Module.imports(module).length===0&&e.memory.buffer.byteLength===131072,'Module boundary');
const pixels=()=>new Uint8Array(e.memory.buffer,e.canvas_pixels(),16384),snap=()=>({value:e.canvas_value(),revision:e.canvas_revision(),sequence:e.canvas_sequence()>>>0,pressed:e.canvas_pressed(),scheme:e.canvas_scheme()});
const glyphs=['01110/10001/10001/10001/10001/10001/01110','00100/01100/00100/00100/00100/00100/01110','01110/10001/00001/00010/00100/01000/11111','11110/00001/00001/01110/00001/00001/11110','00010/00110/01010/10010/11111/00010/00010','11111/10000/10000/11110/00001/00001/11110','01110/10000/10000/11110/10001/10001/01110','11111/00001/00010/00100/01000/01000/01000','01110/10001/10001/01110/10001/10001/01110','01110/10001/10001/01111/00001/00001/01110'].map(s=>s.split('/'));
const frames=[],trace=[];
function render(value,mode,armed=0,stride=192){
 const actual=pixels();actual.fill(0xc3);assert(e.canvas_render(stride)===stride*40,'Render length');
 const expected=new Uint8Array(16384).fill(0xc3),bg=mode?[22,24,30,255]:[245,246,250,255],ink=mode?[235,238,245,255]:[20,22,28,255],button=mode?[80,150,255,255]:[17,99,235,255];
 const rect=(x,y,w,h,color)=>{for(let row=y;row<y+h;row++)for(let col=x;col<x+w;col++)expected.set(color,row*stride+col*4);};
 rect(0,0,48,40,bg);
 for(const [x,action] of [[2,-1],[27,1]])rect(x,23,19,15,armed===action?button.map((v,i)=>i===3?v:Math.floor(v/2)):button);
 rect(8,30,7,2,[255,255,255,255]);rect(33,30,7,2,[255,255,255,255]);rect(36,27,2,8,[255,255,255,255]);
 for(const [digit,left] of [[Math.floor(value/10),11],[value%10,25]])for(let y=0;y<7;y++)for(let x=0;x<5;x++)if(glyphs[digit][y][x]==='1')rect(left+x*2,3+y*2,2,2,ink);
 for(let y=0;y<40;y++)expected.fill(0xa5,y*stride+192,(y+1)*stride);
 assert(Buffer.from(actual).equals(Buffer.from(expected)),'Whole frame differs '+JSON.stringify({value,mode,armed,stride}));
 for(const bad of [0,191,257,0xffffffff])assert(e.canvas_render(bad)===0&&Buffer.from(actual).equals(Buffer.from(expected)),'Invalid render wrote');
 frames.push({value,mode,armed,stride,allocation_sha256:sha(actual),pixel_sha256:stride===192?sha(actual.subarray(0,7680)):null});
}
function packet(kind,x,y,expectedValue,expectedCode,override={}){
 const before=snap(),raw=Buffer.from(pixels()),sequence=override.sequence??before.sequence+1,revision=override.revision??before.revision;
 const code=e.canvas_event(kind,sequence,revision,x,y);assert(code===expectedCode&&e.canvas_value()===expectedValue,'Unexpected transition');
 if(code<0)assert(JSON.stringify(before)===JSON.stringify(snap())&&raw.equals(Buffer.from(pixels())),'Rejected packet mutated state/pixels');
 trace.push({kind,x:Number.isFinite(x)?x:String(x),y,code,...snap()});
}
const press=(x,value,code)=>{packet(1,x,30,e.canvas_value(),0);packet(2,x,30,value,code);};
render(0,0);press(10,0,0);press(36,1,1);render(1,0);
packet(1,36,30,1,0);render(1,0,1);const beforeTheme=snap();assert(e.canvas_set_scheme(1)===0,'Dark setter');assert(JSON.stringify({...snap(),scheme:0})===JSON.stringify(beforeTheme),'Theme changed input state');render(1,1,1);
const dark=snap(),raw=Buffer.from(pixels());assert(e.canvas_set_scheme(2)===-1&&JSON.stringify(dark)===JSON.stringify(snap())&&raw.equals(Buffer.from(pixels())),'Invalid theme changed state');
packet(3,36,30,1,0);packet(2,36,30,1,0);render(1,1);
packet(1,36,30,1,0);packet(2,10,30,1,0);packet(2,36,30,1,0);
for(const [kind,x,y,code,over] of [[0,36,30,-1,{}],[1,NaN,30,-2,{}],[1,36,30,-3,{revision:99}],[1,36,30,-4,{sequence:0}]])packet(kind,x,y,1,code,over);
for(let value=2;value<=99;value++){press(36,value,1);if([9,10,99].includes(value)){render(value,1);assert(e.canvas_set_scheme(0)===0,'Light setter');render(value,0);assert(e.canvas_set_scheme(1)===0,'Dark restore');}}
press(36,99,0);render(99,1,0,208);
for(let value=98;value>=0;value--)press(10,value,1);
press(10,0,0);render(0,1);assert(e.canvas_set_scheme(0)===0,'Light restoration');render(0,0);
press(36,1,1);assert(e.canvas_set_scheme(1)===0,'Independent instance prime');
const fresh=(await WebAssembly.instantiate(module,{})).exports;assert(fresh.canvas_value()===0&&fresh.canvas_sequence()===0&&fresh.canvas_scheme()===0&&e.canvas_value()===1&&e.canvas_scheme()===1&&fresh.memory.buffer!==e.memory.buffer,'New independent instance/reset');
const boundaries=[];
for(const [x,y,delta] of [[2,23,-1],[20.999,37.999,-1],[21,23,0],[2,38,0],[27,23,1],[45.999,37.999,1],[46,23,0],[27,38,0],[1.999,23,0],[27,22.999,0],[-1,-1,0],[24,30,0]]){
 const f=(await WebAssembly.instantiate(module,{})).exports;assert(f.canvas_event(1,1,0,36,30)===0&&f.canvas_event(2,2,0,36,30)===1,'Boundary prime');
 assert(f.canvas_event(1,3,1,x,y)===0&&f.canvas_event(2,4,1,x,y)===(delta?1:0)&&f.canvas_value()===1+delta,'Hit boundary');boundaries.push({x,y,delta,value:f.canvas_value()});
}
let growth=false;try{e.memory.grow(1);}catch{growth=true;}assert(growth&&e.memory.buffer.byteLength===131072,'Fixed memory growth');
console.log(JSON.stringify({state:'passed',module_sha256:sha(bytes),imports:0,frames,trace,boundaries,memory_growth_rejected:true,invalid_scheme_no_mutation:true,appearance_preserves_armed_input:true,new_instance_resets:true,independent_instances:true,scope:'Actual original counter WASM execution; not SwiftUI/native/private protocol parity'}));
