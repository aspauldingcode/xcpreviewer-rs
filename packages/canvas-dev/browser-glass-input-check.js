async page=>{
 await page.waitForFunction(async()=>{const s=await fetch('/api/session').then(r=>r.json());return s.state==='ready'&&s.frame.live_host_id===document.querySelector('#canvas').dataset.liveHostId},null,{timeout:45000});
 const read=()=>page.evaluate(async()=>{const c=document.querySelector('#canvas'),p=c.getContext('2d').getImageData(110,590,260,40).data;return{artifact:c.dataset.artifactSha256,glyph:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',p)),b=>b.toString(16).padStart(2,'0')).join('')};});
 const before=await read(),receipts=[];
 for(let i=0;i<2;i++){
  const old=await read(),response=page.waitForResponse(r=>r.url().endsWith('/api/input'));
  await page.locator('#canvas').click({position:{x:75,y:370}});const r=await response;if(!r.ok())throw Error(await r.text());const receipt=await r.json();if(JSON.stringify(receipt.events)!=='["leftMouseDown","leftMouseUp"]')throw Error('Native order mismatch');receipts.push(receipt);
  await page.waitForFunction(a=>document.querySelector('#canvas').dataset.artifactSha256!==a,old.artifact);
  if(i===0){const active=await read();if(before.glyph===active.glyph)throw Error('Play did not change status glyph');}
 }
 const after=await read(); // Observe restoration; glass/gradient pixels are not assumed stable.
 return{classification:'actual browser click -> owned AppKit events -> GlassWorkspace state -> native raster',before,after,receipts,play_changes_status_pixels:true,same_status_pixels_after_two_clicks:before.glyph===after.glyph,glass_compositor_parity_claimed:false};
}
