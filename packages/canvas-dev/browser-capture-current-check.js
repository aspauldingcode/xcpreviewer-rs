async page => {
  const session = () => page.evaluate(() => fetch('/api/session').then(r => r.json()));
  await page.waitForFunction(() => document.querySelector('#canvas').dataset.liveHostId);
  const before = await session(), steps = [];
  if (!before.can_capture_current || before.platform !== 'macos') throw Error('Live Mac capture is unavailable');
  await page.waitForFunction(sha => document.querySelector('#canvas').dataset.artifactSha256 === sha,
    before.frame.sha256, {timeout:10000});
  let previous = before;
  for (let i = 0; i < 2; i++) {
    await page.waitForTimeout(1200);
    const response = page.waitForResponse(r => r.url().endsWith('/api/capture-current') && r.request().method() === 'POST');
    await page.getByRole('button', {name:'Capture current', exact:true}).click();
    const receipt = await (await response).json(), next = await session();
    if (!receipt.ok || !receipt.same_native_host || receipt.events.length || receipt.event_sequence !== 0)
      throw Error('Capture injected input or was rejected');
    if (next.generation !== before.generation || next.source_sha256 !== before.source_sha256 ||
        next.frame.live_host_id !== before.frame.live_host_id || next.revision !== previous.revision + 1 ||
        next.frame.sha256 === previous.frame.sha256) throw Error('Timer capture state contract failed');
    await page.waitForFunction(sha => document.querySelector('#canvas').dataset.artifactSha256 === sha,
      next.frame.sha256, {timeout:10000});
    steps.push({revision:next.revision, nativeEventSequence:receipt.event_sequence, changedNativeFrame:true});
    previous = next;
  }
  const failure = await page.evaluate(async () => {
    const before = await fetch('/api/session').then(r => r.json());
    const response = await fetch('/api/capture-current', {method:'POST',
      headers:{'Content-Type':'application/json','X-Canvas-Token':before.token},
      body:JSON.stringify({live_host_id:before.frame.live_host_id,expected_frame_sha256:'stale'})});
    const after = await fetch('/api/session').then(r => r.json());
    return {status:response.status, frameRetained:after.frame.sha256 === before.frame.sha256,
      revisionRetained:after.revision === before.revision};
  });
  if (failure.status !== 409 || !failure.frameRetained || !failure.revisionRetained)
    throw Error('Stale frame guard failed');
  const rapidResponse = page.waitForResponse(r => r.url().endsWith('/api/capture-current') && r.request().method() === 'POST');
  await page.getByRole('button', {name:'Capture current', exact:true}).click();
  const rapid = await rapidResponse;
  if (!rapid.ok()) throw Error('Repeat capture used a stale frame');
  const rapidReceipt = await rapid.json();
  await page.waitForFunction(sha => document.querySelector('#canvas').dataset.artifactSha256 === sha,
    rapidReceipt.frame_sha256, {timeout:10000});
  const download = page.waitForEvent('download');
  await page.getByRole('button', {name:'Screenshot PNG'}).click();
  await (await download).saveAs('/Users/8amps/xcpreviewer-rs/output/playwright/mac-current-timer.png');
  return {classification:'actual Chromium button -> owned AppKit capture -> native SwiftUI timer -> WASM/PNG',
    sameHostSourceGeneration:true, noMouseEvents:true, steps, failure, repeatCaptureAccepted:true,
    scale:previous.frame.scale, target:previous.frame.deployment_target, sdk:previous.frame.sdk_version,
    streaming:false, sourceStatePreservingReload:false};
}
