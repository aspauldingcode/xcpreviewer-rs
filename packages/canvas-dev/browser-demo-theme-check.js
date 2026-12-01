async page=>{
 const url=page.url(),port=new URL(url).port;
 const results=[];
 for(const scheme of ['light','dark']){
  await page.getByLabel('Web UI appearance').selectOption(scheme==='light'?'dark':'light');
  await page.getByLabel('Canvas appearance').selectOption(scheme);
  await page.waitForFunction(s=>document.querySelector('#canvas').dataset.colorScheme===s&&document.querySelector('#surface').style.display==='block',scheme,{timeout:120000});
  const value=await page.evaluate(async()=>{const c=document.querySelector('#canvas'),ctx=c.getContext('2d'),s=await fetch('/api/session').then(r=>r.json());return{platform:s.platform,scheme:c.dataset.colorScheme,ui:document.documentElement.dataset.theme,width:c.width,height:c.height,pointWidth:s.frame.width,pointHeight:s.frame.height,scale:s.frame.scale,producer:s.frame.producer,target:s.frame.deployment_target,sdk:s.frame.sdk_version,liveHost:!!c.dataset.liveHostId,diagnostic:document.querySelector('#diagnostic').textContent,background:Array.from(ctx.getImageData(20,20,1,1).data),sha:c.dataset.artifactSha256}});
  if(value.diagnostic||value.ui===scheme||value.scale!==2||!value.target.includes('27.0')||Number(value.sdk.split('.')[0])<27)throw Error('Demo appearance/target check failed: '+JSON.stringify(value));
  if(value.platform==='ios'&&value.liveHost)throw Error('iOS snapshot falsely advertises browser live input');
  const promise=page.waitForEvent('download');await page.getByRole('button',{name:'Screenshot PNG'}).click();await(await promise).saveAs('/private/tmp/demo-'+port+'-'+scheme+'.png');results.push(value);
 }
 if(results[0].sha===results[1].sha||results[0].background[0]<=results[1].background[0])throw Error('Native appearance pixels did not change as expected');
 return {classification:'actual Chromium appearance controls -> native producer -> WASM decode -> canvas -> PNG',results};
}
