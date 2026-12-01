async page=>{
 await page.waitForFunction(()=>document.querySelector('#canvas').dataset.artifactSha256,null,{timeout:90000});
 const result=await page.evaluate(async()=>{
  const s=await fetch('/api/session').then(r=>r.json()),c=document.querySelector('#canvas'),pixels=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
  let min=255,max=0;for(let i=0;i<pixels.length;i+=4){min=Math.min(min,pixels[i],pixels[i+1],pixels[i+2]);max=Math.max(max,pixels[i],pixels[i+1],pixels[i+2]);}
  return {platform:s.platform,state:s.state,producer:s.frame.producer,target:s.frame.deployment_target,sdk:s.frame.sdk_version,deviceOS:s.frame.device_os,width:c.width,height:c.height,scale:s.frame.scale,scheme:c.dataset.colorScheme,sourceMatchesFrame:s.source_sha256===s.frame.source_sha256,decodedArtifactMatches:c.dataset.artifactSha256===s.frame.sha256,diagnostic:document.querySelector('#diagnostic').textContent,range:[min,max],liveInputAdvertised:!!c.dataset.liveHostId};
 });
 if(result.platform!=='ios'||result.state!=='ready'||result.diagnostic||!result.sourceMatchesFrame||!result.decodedArtifactMatches||result.liveInputAdvertised||result.range[1]-result.range[0]<32)throw Error('Physical project snapshot check failed: '+JSON.stringify(result));
 const download=page.waitForEvent('download');await page.getByRole('button',{name:'Screenshot PNG'}).click();await(await download).saveAs('/Users/8amps/.cache/libre-canvas/project-ios-qualification/canvas.png');
 return {classification:'actual Chromium -> WASM decoder -> physical iOS project snapshot; PNG download retained privately',...result,sourceOrImagePublished:false,interactionsAndAllViewsVerified:false};
}
