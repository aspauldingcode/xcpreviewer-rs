const output=document.querySelector('#report'),worker=new Worker('/worker.js');
const assert=(v,m)=>{if(!v)throw Error(m);};
const pending=new Map();let id=0;
worker.onmessage=({data})=>{const p=pending.get(data.id);if(p){clearTimeout(p.timer);pending.delete(data.id);p.resolve(data);}};
function request(body){return new Promise((resolve,reject)=>{const serial=++id,timer=setTimeout(()=>{pending.delete(serial);reject(Error('Worker deadline'));},5000);pending.set(serial,{resolve,timer});worker.postMessage({...body,id:serial});});}
const hash=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
const rows=[];
function check(row,value,revision,pressed){
  assert(row.ok&&row.value===value&&row.revision===revision&&row.pressed===pressed,'WASM state mismatch');
  assert(row.pixels.length===7680,'Pixel extent');
  for(let y=0;y<40;y++)for(let x=0;x<48;x++){
    const at=(y*48+x)*4,inside=x>=8&&x<40&&y>=8&&y<32,want=inside?(value?[0,255,0,255]:[0,0,255,255]):[0,0,0,0];
    assert(want.every((v,i)=>row.pixels[at+i]===v),'Full frame mismatch');
  }
}
async function pointer(kind,x,y,value,revision,pressed){const row=await request({type:'pointer',kind,x,y});check(row,value,revision,pressed);rows.push({kind,x,y,value:row.value,revision:row.revision,sequence:row.sequence,pressed:row.pressed,pixel_sha256:await hash(row.pixels)});return row;}
try{
  const manifest=await(await fetch('/manifest.json')).json(),bytes=await(await fetch('/input.wasm')).arrayBuffer();
  check(await request({type:'load',bytes,sha256:manifest.sha256}),0,0,0);
  await pointer(1,8,8,0,0,1);await pointer(2,8,8,1,1,0);
  await pointer(2,8,8,1,1,0); // Unarmed up.
  await pointer(1,0,0,1,1,0);await pointer(2,10,10,1,1,0);
  await pointer(1,10,10,1,1,1);await pointer(2,48,10,1,1,0);
  await pointer(1,10,10,1,1,1);await pointer(3,0,0,1,1,0);await pointer(2,10,10,1,1,0);
  const imported=Uint8Array.from('0061736d0100000001040160000002090103656e7601780000'.match(/../g),s=>parseInt(s,16)).buffer;
  let failure=await request({type:'load',bytes:imported,sha256:await hash(imported)});assert(!failure.ok&&failure.error.includes('imports forbidden'),'Imported module admitted');
  failure=await request({type:'load',bytes,sha256:'0'.repeat(64)});assert(!failure.ok&&failure.error.includes('hash mismatch'),'Hash mismatch admitted');
  failure=await request({type:'pointer',kind:2,x:NaN,y:10});assert(!failure.ok&&failure.error.includes('-2'),'Invalid coordinate admitted');
  await pointer(1,10,10,1,1,1);await pointer(2,10,10,0,2,0);
  assert(rows.at(-1).sequence===12,'Rejected module/event changed sequence');
  check(await request({type:'load',bytes,sha256:manifest.sha256}),0,0,0);
  output.textContent=JSON.stringify({state:'passed',module_sha256:manifest.sha256,original_component_not_swiftui:true,scope:'Actual browser worker WASM calls; these packets are test messages, not trusted DOM pointer events',full_frames_checked:14,event_packets:12,failure_controls:['imported-module','hash-mismatch','nonfinite-pointer'],trace:rows},null,2);
}catch(error){output.textContent=JSON.stringify({state:'failed',error:String(error),trace:rows},null,2);}
finally{worker.terminate();}
