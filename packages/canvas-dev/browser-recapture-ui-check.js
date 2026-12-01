// Actual browser UI with mocked recapture/session transport; no physical recapture claim.
async page=>{
 const fixture=await page.request.get('http://127.0.0.1:57951/api/session').then(r=>r.json());
 fixture.can_recapture=true;fixture.capture_error=null;
 let calls=0,sourceWrites=0,fail=false,release;const blocked=new Promise(resolve=>release=resolve);
 const route=async r=>{
  const path=new URL(r.request().url()).pathname;
  if(path==='/api/session')return r.fulfill({json:fixture});
  if(path==='/api/environment')return r.fulfill({json:fixture.config});
  if(path==='/api/recapture'){
   calls++;
   if(fail){fixture.capture_error='Owned recapture failure fixture';return r.fulfill({status:500,json:{error:fixture.capture_error}});}
   await blocked;return r.fulfill({json:{ok:true,same_native_process:true}});
  }
  if(path==='/api/source')sourceWrites++;
  return r.fulfill({status:400,json:{error:'Unexpected synthetic test request'}});
 };
 await page.route('**/api/**',route);
 try{
  await page.goto('http://127.0.0.1:57951');await page.waitForFunction(()=>document.querySelector('#canvas').dataset.artifactSha256);
  const button=page.getByRole('button',{name:'Capture current',exact:true});await button.click();
  await page.waitForTimeout(1000);if(await page.locator('#recapture').isEnabled())throw Error('Polling re-enabled an in-flight capture');
  await page.evaluate(()=>document.querySelector('#recapture').click());await page.waitForTimeout(200);if(calls!==1)throw Error('Duplicate capture dispatched');
  release();await page.waitForFunction(()=>document.querySelector('#recapture').textContent==='Capture current'&&!document.querySelector('#recapture').disabled);
  const artifact=await page.locator('#canvas').getAttribute('data-artifact-sha256');
  fail=true;await button.click();await page.waitForFunction(()=>document.querySelector('#diagnostic').textContent.includes('Owned recapture failure fixture'));
  await page.waitForTimeout(1000);if(!(await page.locator('#diagnostic').textContent()).includes('Owned recapture failure fixture'))throw Error('Polling erased capture error');
  if(await page.locator('#canvas').getAttribute('data-artifact-sha256')!==artifact)throw Error('Failure replaced last frame');
  delete fixture.can_recapture;await page.waitForFunction(()=>document.querySelector('#recapture').hidden);if(sourceWrites)throw Error('Unexpected source write');
  return {classification:'actual Chromium UI with simulated recapture/session replies and existing decoded native fixture',duplicateDispatchPrevented:true,captureErrorPersists:true,lastFrameRetained:true,legacyBackendHidesAction:true,sourceWrites,physicalRecaptureExercised:false};
 } finally {
  release();await page.goto('about:blank');await page.unroute('**/api/**',route);
 }
}
