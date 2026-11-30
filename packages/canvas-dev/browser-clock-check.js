async page=>{
 await page.goto('http://127.0.0.1:57948/');
 await page.waitForFunction(()=>document.querySelector('#canvas').dataset.liveHostId,null,{timeout:15000});
 const read=()=>page.evaluate(async()=>{const c=document.querySelector('#canvas'),p=c.getContext('2d').getImageData(580,488,40,52).data;return {width:c.width,height:c.height,artifact:c.dataset.artifactSha256,diagnostic:document.querySelector('#diagnostic').textContent,glyph:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',p)),b=>b.toString(16).padStart(2,'0')).join('')};});
 const before=await read();if(before.width!==1200||before.height!==800||before.diagnostic)throw Error('Expected clean native desktop canvas at2x');
 const imports=await page.evaluate(async()=>WebAssembly.Module.imports(await WebAssembly.compile(await fetch('/canvas-frame.wasm').then(r=>r.arrayBuffer()))).map(i=>i.module+'.'+i.name));
 if(!imports.includes('wasi_snapshot_preview1.clock_time_get'))throw Error('Decoder does not reproduce clock import');
 const canvas=page.locator('#canvas');
 async function click(x){const response=page.waitForResponse(r=>r.url().endsWith('/api/input'));await canvas.click({position:{x,y:257}});const r=await response;if(!r.ok())throw Error(await r.text());const v=await r.json();if(JSON.stringify(v.events)!=='["leftMouseDown","leftMouseUp"]')throw Error('Input order');}
 await click(361);await page.waitForFunction(a=>document.querySelector('#canvas').dataset.artifactSha256!==a,before.artifact);const one=await read();if(before.glyph===one.glyph)throw Error('Plus did not change glyph');
 const download=page.waitForEvent('download');await page.getByRole('button',{name:'Screenshot PNG'}).click();await(await download).saveAs('/private/tmp/canvas-clock-fixed.png');
 await click(239);await page.waitForFunction(a=>document.querySelector('#canvas').dataset.artifactSha256!==a,one.artifact);const zero=await read();if(zero.glyph!==before.glyph||zero.diagnostic)throw Error('Minus did not restore clean glyph');
 return {classification:'actual Chromium, rebuilt WASI decoder, native SwiftUI counter, PNG download',imports,before,one,zero,plusChangesGlyph:true,minusRestoresGlyph:true,clockFunctionCallCount:'not instrumented; clock behavior separately covered by synthetic host tests'};
}
