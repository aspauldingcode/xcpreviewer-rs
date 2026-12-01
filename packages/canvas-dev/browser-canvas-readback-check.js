async page => {
  const session = () => page.evaluate(() => fetch('/api/session').then(r => r.json()));
  const initial = await session();
  const read = () => page.evaluate(() => {
    const c = document.querySelector('#canvas');
    return {artifact: c.dataset.artifactSha256,
      attributes: c.getContext('2d').getContextAttributes(),
      pixels: Array.from(c.getContext('2d').getImageData(100,580,320,190).data)};
  });
  await page.waitForFunction(sha => document.querySelector('#canvas').dataset.artifactSha256 === sha,
    initial.frame.sha256, {timeout:15000});
  const baseline = await read(), rounds = [];
  for (let n = 0; n < 2; n++) {
    await page.reload();
    await page.waitForFunction(sha => document.querySelector('#canvas').dataset.artifactSha256 === sha,
      baseline.artifact, {timeout:15000});
    const current = await read(), state = await session();
    if (state.generation !== initial.generation || state.source_sha256 !== initial.source_sha256 ||
        state.frame.live_host_id !== initial.frame.live_host_id || state.revision !== initial.revision)
      throw Error('Reload changed native session');
    let changedChannels = 0, maxDelta = 0;
    baseline.pixels.forEach((value, i) => {
      const delta = Math.abs(value - current.pixels[i]);
      if (delta) changedChannels++;
      maxDelta = Math.max(maxDelta, delta);
    });
    rounds.push({changedChannels, maxDelta, willReadFrequently:current.attributes.willReadFrequently});
  }
  const result = {classification:'actual browser reload/readback of identical native artifact; no native input',
    scheme: initial.frame.color_scheme, sameNativeSession:true, rounds};
  if (rounds.some(r => r.changedChannels || !r.willReadFrequently))
    throw Error('Readback contract failed: '+JSON.stringify(result));
  return result;
}
