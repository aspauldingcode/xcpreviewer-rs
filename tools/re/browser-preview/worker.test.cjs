// Synthetic host-boundary tests; actual decoder/browser checks are separate.
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const source=fs.readFileSync(__dirname+'/worker.js','utf8');
async function run(start,name='clock_time_get'){
 let result;const memory=new WebAssembly.Memory({initial:1});
 const context={Uint8Array,DataView,TextDecoder,BigInt,Date:{now:()=>1700000000000},performance:{now:()=>1234.5},
  fetch:async()=>({ok:true,arrayBuffer:async()=>new ArrayBuffer(0)}),self:{postMessage:r=>{result=r}},
  WebAssembly:{compile:async()=>({}),Module:{imports:()=>[{module:'wasi_snapshot_preview1',kind:'function',name}]},
   instantiate:async(_,imports)=>({exports:{memory,_start:()=>start(imports.wasi_snapshot_preview1,new DataView(memory.buffer))}})}};
 vm.runInNewContext(source,context);await context.self.onmessage({data:{input:new ArrayBuffer(0)}});return result;
}
test('realtime and monotonic clocks write little-endian nanoseconds',async()=>{
 const r=await run((w,v)=>{assert.equal(w.clock_time_get(0,0n,8),0);assert.equal(v.getBigUint64(8,true),1700000000000000000n);assert.equal(w.clock_time_get(1,0n,16),0);assert.equal(v.getBigUint64(16,true),1234500000n)});assert.equal(r.ok,true);
});
test('unsupported clock returns EINVAL without writing',async()=>{
 const r=await run((w,v)=>{v.setBigUint64(8,77n,true);assert.equal(w.clock_time_get(2,0n,8),28);assert.equal(v.getBigUint64(8,true),77n)});assert.equal(r.ok,true);
});
test('out-of-range clock output rejects',async()=>{
 const r=await run(w=>w.clock_time_get(0,0n,65532));assert.equal(r.ok,false);assert.match(r.error,/memory range/);
});
test('unknown import remains rejected',async()=>{
 const r=await run(()=>assert.fail('must not instantiate'),'random_get');assert.equal(r.ok,false);assert.match(r.error,/Unsupported preview engine import: random_get/);
});
