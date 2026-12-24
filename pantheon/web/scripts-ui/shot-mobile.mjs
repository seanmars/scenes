import { chromium } from 'playwright-core';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';

const [page_, steps_, size = '390x844', scale = '2'] = process.argv.slice(2);
const [width, height] = size.split('x').map(Number);
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: Number(scale), hasTouch: true, isMobile: true });
const page = await context.newPage();
page.on('console', (message) => console.log(`[${message.type()}] ${message.text()}`));
page.on('pageerror', (error) => console.log(`[pageerror] ${error.stack}`));
await page.goto(pathToFileURL(page_).href);
await page.waitForFunction('window.__ready === true', null, { timeout: 90000 });
const session = await context.newCDPSession(page);
for (const step of JSON.parse(await readFile(steps_, 'utf8'))) {
  if (step.eval) {
    const result = await page.evaluate(step.eval);
    if (result !== undefined) console.log(JSON.stringify(result));
  }
  for (const [type, touchPoints] of step.touch ?? []) await session.send('Input.dispatchTouchEvent', { type, touchPoints });
  await page.waitForTimeout(step.wait ?? 800);
  if (step.out) await page.screenshot({ path: step.out });
}
await browser.close();
