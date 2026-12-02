// Independent integer rectangle oracle; not a host app renderer.
import fs from 'node:fs';import crypto from 'node:crypto';import assert from 'node:assert/strict';
const bytes=fs.readFileSync(process.argv[2]),module=await WebAssembly.compile(bytes),sha=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(WebAssembly.Module.imports(module).length,0);
const e=(await WebAssembly.instantiate(module,{})).exports,at=e.canvas_pixels()>>>0;
assert.equal(e.memory.buffer.byteLength,131072);assert.equal(e.canvas_capacity(),16384);
const allocation=new Uint8Array(e.memory.buffer,at,16384),frames=[],trace=[];
const opacity=process.argv[3]==='opacity',rounded=process.argv[3]==='rounded',measurement=process.argv[3]==='measurement',hstack=process.argv[3]==='hstack',vstack=process.argv[3]==='vstack';assert.ok(process.argv[3]===undefined||opacity||rounded||measurement||hstack||vstack,'Unknown fixture model');
// Frozen row insets from pixel-center circular geometry, not implementation calls.
const redInsets=[4,2,1,1,0,0,0,0,0,0,0,0,1,1,2,4],greenInsets=[2,1,0,0,0,0,1,2];
function frame(accent,stride){
 allocation.fill(0xc3);assert.equal(e.canvas_render(stride),stride*40);
 const expected=Buffer.alloc(16384,0xc3);
 for(let y=0;y<40;y++){
  for(let x=0;x<48;x++){
   let rgba=[0,0,0,0];
   if(x>=4&&x<44&&y>=4&&y<36)rgba=opacity?[0,0,255,64]:[0,0,255,255];
   if(hstack||vstack){
    if(accent&&x>=12&&x<24&&y>=(vstack?11:16)&&y<(vstack?19:24))rgba=[255,0,0,255];
    if(accent&&x>=28&&x<36&&y>=(vstack?9:14)&&y<(vstack?21:26))rgba=[0,255,0,255];
    if(vstack&&accent&&x>=14&&x<34&&y>=25&&y<31)rgba=[0,255,0,255];
    if(!accent&&x>=4&&x<44&&y>=4&&y<36)rgba=[255,0,0,255];
   }else if(measurement){
    if(x>=(accent?10:12)&&x<(accent?38:36)&&y>=10&&y<30)rgba=[255,0,0,255];
   }else if(x>=12&&x<36&&y>=12&&y<28&&(!rounded||!accent||(x>=12+redInsets[y-12]&&x<36-redInsets[y-12])))rgba=opacity?[170,0,85,96]:[255,0,0,255];
   if(!hstack&&!vstack&&accent&&x>=(measurement?17:18)&&x<(measurement?31:30)&&y>=16&&y<24&&(!rounded||(x>=18+greenInsets[y-16]&&x<30-greenInsets[y-16])))rgba=opacity?[73,146,36,112]:[0,255,0,255];
   expected.set(rgba,y*stride+x*4);
  }
  expected.fill(0xa5,y*stride+192,(y+1)*stride);
 }
 assert.deepEqual(Buffer.from(allocation),expected);
 frames.push({accent,stride,allocation_sha256:sha(allocation)});
 for(const bad of [0,191,257,0xffffffff]){assert.equal(e.canvas_render(bad),0);assert.deepEqual(Buffer.from(allocation),expected);}
}
function event(kind,serial,revision,x,y,result,value,pressed){
 const rc=e.canvas_event(kind,serial,revision,x,y);assert.equal(rc,result);assert.equal(e.canvas_value(),value);assert.equal(e.canvas_pressed(),pressed);
 trace.push({kind,serial,expected_revision:revision,x,y,result:rc,value:e.canvas_value(),revision:e.canvas_revision(),sequence:e.canvas_sequence(),pressed:e.canvas_pressed()});
}
for(const stride of [192,197,256])frame(true,stride);
event(1,1,0,20,20,0,0,1);event(2,2,0,20,20,1,1,0);
for(const stride of [192,197,256])frame(false,stride);
event(1,3,1,20,20,0,1,1);event(3,4,1,20,20,0,1,0);frame(false,192);
event(2,5,1,20,20,0,1,0);event(1,6,1,20,20,0,1,1);event(2,7,1,20,20,1,0,0);frame(true,192);
const before=Buffer.from(allocation);event(0,8,2,20,20,-1,0,0);assert.deepEqual(Buffer.from(allocation),before);assert.equal(e.canvas_sequence(),7);
console.log(JSON.stringify({state:'passed',module_sha256:sha(bytes),imports:0,memory_bytes:131072,frames,trace,invalid_render_no_write:frames.length*4,scope:'Actual original LibreUI result-builder generic composition and runtime if/else; not SwiftUI framework/native layout parity'}));
