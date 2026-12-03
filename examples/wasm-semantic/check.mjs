// Independent explicit trait/rectangle oracle; not a product host view model.
import fs from 'node:fs';import crypto from 'node:crypto';import assert from 'node:assert/strict';
const bytes=fs.readFileSync(process.argv[2]),module=await WebAssembly.compile(bytes),sha=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(WebAssembly.Module.imports(module).length,0);
const e=(await WebAssembly.instantiate(module,{})).exports,at=e.canvas_pixels()>>>0;
assert.equal(e.memory.buffer.byteLength,131072);assert.equal(e.canvas_capacity(),16384);
const allocation=new Uint8Array(e.memory.buffer,at,16384),frames=[],trace=[],schemes=[];let scheme=0;
const state=()=>[e.canvas_value(),e.canvas_revision(),e.canvas_sequence(),e.canvas_pressed()];
function frame(accent,stride){
 allocation.fill(0xc3);assert.equal(e.canvas_render(stride),stride*40);assert.equal(e.canvas_scheme(),scheme,'Scope leaked out of render');
 const expected=Buffer.alloc(16384,0xc3);
 for(let y=0;y<40;y++){
  for(let x=0;x<48;x++){
   let rgba=[0,0,0,0];
   if(x>=4&&x<44&&y>=4&&y<36)rgba=[128,128,128,255];
   if(accent&&x>=10&&x<22&&y>=12&&y<28)rgba=scheme?[192,192,192,255]:[64,64,64,255];
   const left=accent?26:18;
   if(x>=left&&x<left+12&&y>=12&&y<28){
    const inset=[2,1,0,0,0,0,0,0,0,0,0,0,0,0,1,2][y-12];
    const covered=x-left>=inset&&x-left<12-inset;
    rgba=covered||scheme?[255,255,255,255]:[0,0,0,255];
   }
   if(x>=20&&x<24&&y>=18&&y<22)rgba=[0,0,0,255];
   if(x>=24&&x<28&&y>=18&&y<22)rgba=[255,255,255,255];
   expected.set(rgba,y*stride+x*4);
  }
  expected.fill(0xa5,y*stride+192,(y+1)*stride);
 }
 assert.deepEqual(Buffer.from(allocation),expected);frames.push({accent,scheme,stride,allocation_sha256:sha(allocation)});
 for(const bad of [0,191,257,0xffffffff]){assert.equal(e.canvas_render(bad),0);assert.deepEqual(Buffer.from(allocation),expected);assert.equal(e.canvas_scheme(),scheme);}
}
function event(kind,serial,revision,result,value,pressed){
 const rc=e.canvas_event(kind,serial,revision,20,20);assert.equal(rc,result);assert.equal(e.canvas_value(),value);assert.equal(e.canvas_pressed(),pressed);
 trace.push({kind,serial,expected_revision:revision,result:rc,value:e.canvas_value(),revision:e.canvas_revision(),sequence:e.canvas_sequence(),pressed:e.canvas_pressed()});
}
function setScheme(next){
 const before=state();assert.equal(e.canvas_set_scheme(next),0);scheme=next;assert.equal(e.canvas_scheme(),next);assert.deepEqual(state(),before);schemes.push({scheme:next,state:before});
}
for(const stride of [192,197,256])frame(true,stride);
event(1,1,0,0,0,1);event(2,2,0,1,1,0);
for(const stride of [192,197,256])frame(false,stride);
setScheme(1);frame(false,192);setScheme(0);frame(false,192);
event(1,3,1,0,1,1);event(3,4,1,0,1,0);frame(false,192);
event(2,5,1,0,1,0);event(1,6,1,0,1,1);event(2,7,1,1,0,0);frame(true,192);
const invalid=Buffer.from(allocation);event(0,8,2,-1,0,0);assert.deepEqual(Buffer.from(allocation),invalid);assert.equal(e.canvas_sequence(),7);
setScheme(1);for(const stride of [192,197,256])frame(true,stride);
event(1,8,2,0,0,1);setScheme(0);frame(true,192);setScheme(1);frame(true,192);event(3,9,2,0,0,0);frame(true,192);
const oldState=state(),dark=Buffer.from(allocation);assert.equal(e.canvas_set_scheme(2),-1);assert.equal(e.canvas_scheme(),1);assert.deepEqual(state(),oldState);assert.deepEqual(Buffer.from(allocation),dark);
setScheme(0);frame(true,192);assert.equal(frames[0].allocation_sha256,frames.at(-1).allocation_sha256);
console.log(JSON.stringify({state:'passed',module_sha256:sha(bytes),imports:0,memory_bytes:131072,frames,trace,schemes,invalid_render_no_write:frames.length*4,invalid_scheme_no_mutation:true,scope:'Original lazily resolved Color.primary, stored value across overrides, rounded fill/background/opacity and absent-child layout; not native semantic color or Text parity'}));
