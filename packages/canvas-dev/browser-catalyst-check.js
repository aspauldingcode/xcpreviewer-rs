async page=>{
 // Run only on a disposable UIKitCompatibility.swift demo copy. This edits that copy.
 const assert=(v,m)=>{if(!v)throw Error(m);};
 const read=()=>page.evaluate(async()=>{const c=document.querySelector('#canvas'),ctx=c.getContext('2d'),s=await fetch('/api/session').then(r=>r.json()),p=ctx.getImageData(0,0,c.width,c.height).data;return{platform:s.platform,state:s.state,revision:s.revision,source:c.dataset.sourceSha256,artifact:c.dataset.artifactSha256,width:c.width,height:c.height,scale:Number(c.dataset.renderScale),scheme:c.dataset.colorScheme,ui:document.documentElement.dataset.theme,background:Array.from(ctx.getImageData(20,20,1,1).data),pixels:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',p)),b=>b.toString(16).padStart(2,'0')).join(''),live:!!c.dataset.liveHostId,idiom:s.frame.runtime_idiom,safeArea:[s.frame.safe_area_top,s.frame.safe_area_bottom],target:s.frame.deployment_target,sdk:s.frame.sdk_version,diagnostic:document.querySelector('#diagnostic').textContent};});
 const wait=async(scheme,scale)=>page.waitForFunction(({scheme,scale})=>{const c=document.querySelector('#canvas');return c.dataset.colorScheme===scheme&&Number(c.dataset.renderScale)===scale&&!document.querySelector('#screenshot').disabled&&!document.querySelector('#diagnostic').textContent;},{scheme,scale},{timeout:90000});
 await wait('light',2);const results=[];
 for(const scheme of ['light','dark']){
  await page.getByLabel('Web UI appearance').selectOption(scheme==='light'?'dark':'light');
  await page.getByLabel('Canvas appearance').selectOption(scheme);await wait(scheme,2);
  const value=await read();assert(value.platform==='catalyst'&&!value.live&&value.idiom===1,'Expected local Catalyst snapshot');assert(value.ui!==scheme&&value.width===780&&value.height===1280,'Theme independence/native Retina failure');results.push(value);
 }
 assert(results[0].background[0]>results[1].background[0]&&results[0].pixels!==results[1].pixels,'Native theme pixels unchanged');
 await page.getByLabel('Web UI appearance').selectOption('auto');await page.getByLabel('Canvas appearance').selectOption('auto');
 for(const scheme of ['light','dark']){await page.emulateMedia({colorScheme:scheme});await wait(scheme,2);const v=await read();assert(v.ui===scheme,'Browser Auto UI did not sync');results.push(v);}
 await page.getByLabel('@2x Retina').uncheck();await wait('dark',1);const one=await read();assert(one.width===390&&one.height===640,'1x native extent incorrect');
 await page.getByLabel('@2x Retina').check();await wait('dark',2);
 const download=page.waitForEvent('download');await page.getByRole('button',{name:'Screenshot PNG'}).click();const file=await download;await file.saveAs('/private/tmp/catalyst-browser-dark@2x.png');
 const editor=page.getByRole('textbox',{name:'Swift source'}),original=await editor.inputValue(),initial=await read();assert(original.includes('Text("Local UIKit")'),'Requires disposable UIKit fixture');
 const changed=original.replace('Text("Local UIKit")','Text("Reloaded UIKit")'),invalid='import SwiftUI\n@MainActor func makePreview() -> some View { MissingUIKitFixture() }';
 let edited,failed,recovered;
 try{
  await editor.fill(changed);
  await page.waitForFunction(old=>document.querySelector('#canvas').dataset.sourceSha256!==old,initial.source,{timeout:90000});edited=await read();assert(edited.pixels!==initial.pixels,'Source edit did not change pixels');
  await editor.fill(invalid);await page.getByRole('status').filter({hasText:'Build failed'}).waitFor({timeout:90000});failed=await read();assert(failed.pixels===edited.pixels&&failed.artifact===edited.artifact,'Failure replaced last good frame');
 }finally{
  // Avoid overwriting an unrelated concurrent edit.
  const current=await editor.inputValue();if(current===changed||current===invalid){await editor.fill(original);await page.getByRole('button',{name:'Save',exact:true}).click();}
 }
 await page.waitForFunction(hash=>document.querySelector('#canvas').dataset.sourceSha256===hash&&!document.querySelector('#diagnostic').textContent,initial.source,{timeout:90000});recovered=await read();assert(recovered.pixels===initial.pixels,'Restored source pixels differ');
 return{classification:'actual local UIKit native capture -> browser WASM decoder -> canvas',appearance:results,oneX:one,screenshot:file.suggestedFilename(),sourceReload:{initial,edited,failureRetainedFullPixels:failed.pixels===edited.pixels,recovered},phoneUsed:false,simulatorUsed:false};
}
