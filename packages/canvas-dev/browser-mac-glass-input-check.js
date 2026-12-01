async page => {
  // Coordinates qualified against the 600x400pt desktop demo, including 32pt chrome.
  // This exercises browser -> owned AppKit mouse events, not a private input protocol.
  await page.waitForFunction(() => document.querySelector('#canvas').dataset.liveHostId);
  const session = () => page.evaluate(() => fetch('/api/session').then(r => r.json()));
  const before = await session();
  await page.waitForFunction(sha => document.querySelector('#canvas').dataset.artifactSha256 === sha,
    before.frame.sha256, {timeout: 10000});
  const canvas = page.locator('#canvas');
  const extent = await canvas.boundingBox();
  if (before.state !== 'ready' || before.frame.scale !== 2 ||
      Math.abs(extent.width - 600) > 1 || Math.abs(extent.height - 400) > 1)
    throw Error('Requires ready 600x400pt desktop at native2x');
  const region = () => page.evaluate(() => {
    const c = document.querySelector('#canvas');
    return Array.from(c.getContext('2d').getImageData(100, 580, 320, 190).data);
  });
  const baseline = await region();
  const steps = [];
  async function click(label, x) {
    const previous = await session();
    const response = page.waitForResponse(r => r.url().endsWith('/api/input') && r.request().method() === 'POST');
    await canvas.click({position: {x, y: 369}});
    const receipt = await (await response).json();
    if (!receipt.ok) throw Error('Native input rejected: ' + JSON.stringify(receipt));
    await page.mouse.move(550, 140);
    const next = await session();
    await page.waitForFunction(sha => document.querySelector('#canvas').dataset.artifactSha256 === sha,
      next.frame.sha256, {timeout: 10000});
    if (next.revision <= previous.revision) throw Error('Native input did not advance revision');
    if (next.generation !== before.generation || next.source_sha256 !== before.source_sha256 ||
        next.frame.live_host_id !== before.frame.live_host_id)
      throw Error('Interaction replaced native host or source');
    steps.push({label, revision: next.revision, eventSequence: next.frame.input_event_sequence});
  }
  await click('Play', 65);
  const playing = await region();
  if (JSON.stringify(playing) === JSON.stringify(baseline)) throw Error('Play did not change native pixels');
  await click('Save', 180);
  const saved = await region();
  if (JSON.stringify(saved) === JSON.stringify(playing)) throw Error('Save did not change native pixels');
  const download = page.waitForEvent('download');
  await page.getByRole('button', {name: 'Screenshot PNG'}).click();
  await (await download).saveAs('/Users/8amps/xcpreviewer-rs/output/playwright/mac-glass-playing-saved.png');
  await click('Pause', 65);
  await click('Saved', 180);
  const restored = await region();
  if (JSON.stringify(restored) !== JSON.stringify(baseline)) throw Error('Native label region did not restore');
  return {classification: 'actual Chromium/WASM -> owned AppKit mouse events -> native SwiftUI state',
    nativeScale: before.frame.scale, scheme: before.frame.color_scheme,
    sameHostAndGeneration: true, labelPixelsRestored: true, steps,
    privateInputParity: false, exactGlassCompositorParity: false};
}
