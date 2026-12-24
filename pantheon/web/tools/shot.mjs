import { chromium } from 'playwright-core';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    steps: { type: 'string' },
    eval: { type: 'string', default: '' },
    out: { type: 'string', default: 'shots/shot.png' },
    size: { type: 'string', default: '1600x900' },
    ready: { type: 'string', default: 'window.__ready === true || window.__failed === true' },
    wait: { type: 'string', default: '1500' },
    timeout: { type: 'string', default: '45000' },
    quiet: { type: 'boolean', default: false },
  },
});

const [width, height] = values.size.split('x').map(Number);
const steps = values.steps
  ? JSON.parse(await readFile(values.steps, 'utf8'))
  : [{ eval: values.eval, out: values.out, wait: Number(values.wait) }];

const browser = await chromium.launch({
  channel: 'chrome',
  headless: true,
  args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader=false', '--disable-gpu-vsync', '--disable-frame-rate-limit', '--autoplay-policy=no-user-gesture-required'],
});
const page = await browser.newPage({ viewport: { width, height } });
let broken = false;
page.on('console', (message) => {
  if (message.text().includes('Shader Error')) {
    if (!broken) console.log(message.text().slice(0, 1800));
    broken = true;
    return;
  }
  if (broken && message.text().includes('useProgram')) return;
  if (!values.quiet || message.type() === 'error') console.log(`[${message.type()}] ${message.text()}`);
});
page.on('pageerror', (error) => console.log(`[pageerror] ${error.stack ?? error}`));
page.on('request', (request) => {
  if (/^https?:/.test(request.url())) console.log(`[NETWORK] ${request.url()}`);
});

let failed = false;
try {
  await page.goto(pathToFileURL(positionals[0]).href);
  await page.waitForFunction(values.ready, null, { timeout: Number(values.timeout) });
  for (const step of steps) {
    if (broken) throw new Error('shader error');
    const result = step.eval ? await page.evaluate(step.eval) : undefined;
    if (result !== undefined) console.log(`[result] ${JSON.stringify(result)}`);
    await page.waitForTimeout(step.wait ?? Number(values.wait));
    if (step.out) {
      await page.screenshot({ path: step.out });
      console.log(`[shot] ${step.out}`);
    }
  }
} catch (error) {
  failed = true;
  console.log(`[failed] ${error.message}`);
  await page.screenshot({ path: 'shots/failed.png' }).catch(() => {});
}
await browser.close();
process.exit(failed ? 1 : 0);
