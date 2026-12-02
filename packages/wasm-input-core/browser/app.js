const canvas=document.querySelector('canvas'),status=document.querySelector('#status');
const worker=new Worker('/worker.js'),pending=new Map();let serial=0,chain=Promise.resolve(),active=null;
const trace=[];
worker.onmessage=({data})=>{const p=pending.get(data.id);if(!p)return;pending.delete(data.id);clearTimeout(p.timer);data.ok?p.resolve(data):p.reject(Error(data.error));};
worker.onerror=()=>{status.textContent='Worker failed; last frame retained';for(const p of pending.values()){clearTimeout(p.timer);p.reject(Error('Worker failed'));}pending.clear();};
function request(body){return new Promise((resolve,reject)=>{const id=++serial;const timer=setTimeout(()=>{pending.delete(id);reject(Error('Worker deadline exceeded'));},5000);pending.set(id,{resolve,reject,timer});worker.postMessage({...body,id});});}
async function display(data){
  canvas.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(data.pixels),48,40),0,0);
  const readback=canvas.getContext('2d').getImageData(0,0,48,40).data;
  if(!readback.every((v,i)=>v===data.pixels[i]))throw Error('Canvas readback differs from WASM');
  const digest=await crypto.subtle.digest('SHA-256',readback);
  canvas.dataset.pixelSha256=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('');
  status.textContent=`WASM value ${data.value} · revision ${data.revision} · sequence ${data.sequence} · capture ${data.pressed}`;
  canvas.dataset.value=String(data.value);canvas.dataset.revision=String(data.revision);canvas.dataset.sequence=String(data.sequence);canvas.dataset.pressed=String(data.pressed);
}
function send(kind,event){
  const r=canvas.getBoundingClientRect(),x=(event.clientX-r.left)*48/r.width,y=(event.clientY-r.top)*40/r.height;
  chain=chain.then(()=>request({type:'pointer',kind,x,y})).then(display).catch(error=>{status.textContent=error.message+'; last frame retained';});
  trace.push({kind,x,y,trusted:event.isTrusted,pointerType:event.pointerType});document.querySelector('#trace').textContent=JSON.stringify(trace,null,2);
  return chain;
}
canvas.addEventListener('pointerdown',event=>{if(event.button!==0||!event.isPrimary||active!==null)return;active=event.pointerId;canvas.setPointerCapture(active);send(1,event);event.preventDefault();});
canvas.addEventListener('pointerup',event=>{if(event.pointerId!==active)return;active=null;send(2,event);});
canvas.addEventListener('pointercancel',event=>{if(event.pointerId!==active)return;active=null;send(3,event);});
canvas.addEventListener('lostpointercapture',event=>{if(event.pointerId!==active)return;active=null;send(3,event);});
window.addEventListener('blur',()=>{if(active===null)return;active=null;chain=chain.then(()=>request({type:'pointer',kind:3,x:0,y:0})).then(display).catch(error=>{status.textContent=error.message;});});
try{
  const manifest=await(await fetch('/manifest.json')).json();
  const bytes=await(await fetch('/input.wasm')).arrayBuffer();
  await display(await request({type:'load',bytes,sha256:manifest.sha256}));canvas.dataset.ready='true';
}catch(error){status.textContent=error.message;}
