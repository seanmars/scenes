import { chromium } from 'playwright-core';
import { pathToFileURL } from 'node:url';

const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
const problems = [];
page.on('pageerror', (error) => problems.push(`pageerror ${error.message}`));
page.on('console', (message) => { if (message.type() === 'error') problems.push(`console ${message.text().slice(0, 300)}`); });
page.on('request', (request) => { if (/^(https?|wss?):/.test(request.url())) problems.push(`network ${request.url()}`); });
await page.goto(pathToFileURL(process.argv[2] ?? 'dist/pantheon.html').href);
await page.waitForFunction('window.__ready === true || window.__failed', null, { timeout: 45000 });

const results = [];
const check = (name, ok, detail = '') => results.push(`${ok ? 'PASS' : 'FAIL'} ${name} ${detail}`);
const camera = () => page.evaluate('({ p: [...app.camera.position], h: app.camera.heading, v: app.camera.pitch, f: app.camera.fov, place: app.camera.place })');
const place = async (position, target, extra = '') => {
  await page.evaluate(`director.stage({ position: ${JSON.stringify(position)}, target: ${JSON.stringify(target)}, fov: 60 });${extra}0`);
  await page.waitForTimeout(300);
};
const hold = async (key, ms) => { await page.keyboard.down(key); await page.waitForTimeout(ms); await page.keyboard.up(key); await page.waitForTimeout(350); };
const moved = (a, b) => a.p.map((v, k) => b.p[k] - v);

await page.click('.enter');
await page.waitForTimeout(500);
const flying = await camera();
await page.keyboard.down('KeyW'); await page.waitForTimeout(300); await page.keyboard.up('KeyW');
check('movement interrupts the intro flight', await page.evaluate('director.controls.flight === null'), JSON.stringify(flying.p.map(Math.round)));

await place([0, 6, 70], [0, 6, 40]);
for (const [key, axis, sign] of [['KeyW', 2, -1], ['KeyS', 2, 1], ['KeyA', 0, -1], ['KeyD', 0, 1], ['Space', 1, 1], ['ShiftLeft', 1, -1]]) {
  const before = await camera();
  await hold(key, 500);
  const delta = moved(before, await camera());
  check(key, delta[axis] * sign > 1 && Math.abs(delta[(axis + 1) % 3]) < 0.3, JSON.stringify(delta.map((v) => +v.toFixed(2))));
}

const beforeZoom = await camera();
await page.mouse.move(640, 300);
await page.mouse.wheel(0, -600);
await page.waitForTimeout(900);
const zoomed = await camera();
check('wheel up zooms in', zoomed.f < beforeZoom.f - 5, `${beforeZoom.f.toFixed(1)} -> ${zoomed.f.toFixed(1)}`);
await page.mouse.wheel(0, 1200);
await page.waitForTimeout(900);
check('wheel down zooms out', (await camera()).f > zoomed.f + 5, `${(await camera()).f.toFixed(1)}`);

await place([0, 6, 70], [0, 6, 40]);
const beforeLook = await camera();
await page.mouse.move(640, 300); await page.mouse.down(); await page.mouse.move(840, 220, { steps: 8 }); await page.mouse.up();
await page.waitForTimeout(500);
const looked = await camera();
check('drag turns the view', Math.abs(looked.h - beforeLook.h) > 5 && Math.abs(looked.v - beforeLook.v) > 3, `heading ${beforeLook.h.toFixed(0)} -> ${looked.h.toFixed(0)}, pitch ${beforeLook.v.toFixed(0)} -> ${looked.v.toFixed(0)}`);

await page.mouse.click(640, 300);
await page.waitForTimeout(400);
const locked = await page.evaluate('document.pointerLockElement !== null');
if (locked) {
  const start = await camera();
  await page.mouse.move(700, 330, { steps: 5 });
  await page.waitForTimeout(400);
  check('pointer lock looks around', Math.abs((await camera()).h - start.h) > 1);
  await page.evaluate('document.exitPointerLock()');
} else check('pointer lock', false, 'not granted in headless');

await place([-24, 6, 60], [-24, 6, 0], "app.set('speed', 30);");
await page.evaluate(`window.closest = 99; window.watcher = setInterval(() => { const [x, , z] = app.camera.position; closest = Math.min(closest, Math.hypot(x, z)); }, 4); 0`);
await hold('KeyW', 2500);
const closest = await page.evaluate('clearInterval(watcher), closest');
check('collision keeps the camera outside the drum', closest > 27.9 && closest < 30, `closest radius ${closest.toFixed(2)} m, wall 27.90 m`);

await place([0, 1.7, 60], [0, 1.7, 0], "app.set('mode','walk');app.set('speed',14);");
await hold('KeyW', 14500);
const inside = await camera();
check('walk through the door into the rotunda', ['rotunda', 'exedra'].includes(inside.place), `${inside.place} ${JSON.stringify(inside.p.map((v) => +v.toFixed(1)))}`);
check('walking eye height', Math.abs(inside.p[1] - 1.68) < 0.1);

const stroll = async (from, to) => {
  await place(from, to, "app.set('mode','walk');app.set('speed',4);");
  await hold('KeyW', 3500);
  return camera();
};
const pew = await stroll([-3.4, 1.7, -2.5], [-3.4, 1.7, -20]);
check('pews stop the walker', pew.p[2] > -6.9 && pew.p[2] < -5.5, `z ${pew.p[2].toFixed(2)}, first row -7.0`);
const tomb = await stroll([-12, 1.7, -4.97], [-20, 1.7, -8.28]);
const reached = Math.hypot(tomb.p[0], tomb.p[2]);
check('ropes let the walker reach the tomb of Raphael', reached > 18.6 && reached < 21, `radius ${reached.toFixed(2)} m`);
await page.evaluate("app.set('mode','fly')");

const shownPoints = async (era) => {
  await place([0, 1.75, 2], [0, 5, -20], `app.set('era','${era}');`);
  await page.waitForTimeout(400);
  return page.evaluate("[...document.querySelectorAll('.marker.is-shown')].map((node) => node.textContent)");
};
const today = await shownPoints('today');
const ancient = await shownPoints('antiquity');
check('church points only show today', today.some((text) => text.includes('主祭壇')) && !ancient.some((text) => text.includes('主祭壇')), `${today.length} points today, ${ancient.length} in AD 126`);
await page.evaluate("app.set('era','today')");

const probe = async (key, expression, expected) => { await page.keyboard.press(key); await page.waitForTimeout(200); const value = await page.evaluate(expression); check(`key ${key}`, value === expected, `${expression} = ${value}`); };
await probe('KeyT', 'app.state.playing', true);
await page.waitForTimeout(600);
await probe('KeyT', 'app.state.playing', false);
await probe('KeyN', 'app.state.weather', 'fair');
await probe('KeyX', 'app.state.section.on', true);
await probe('KeyX', 'app.state.section.on', false);
await probe('KeyM', 'app.state.overlays.sphere', true);
check('no errors or network requests', problems.length === 0, problems.slice(0, 5).join(' | '));
console.log(results.join('\n'));
await browser.close();
process.exitCode = results.some((line) => line.startsWith('FAIL')) ? 1 : 0;
