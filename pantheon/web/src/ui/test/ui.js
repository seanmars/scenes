import { createUI } from '../index.js';
import { createOverlays } from '../overlays.js';
import { createAudio } from '../../audio/index.js';
import { VIEWS } from '../../content/index.js';
import { createMock } from './mock.js';

async function main() {
  const mock = await createMock({ overlaysFactory: createOverlays });
  const { app } = mock;
  const root = document.createElement('div');
  document.body.append(root);
  const ui = createUI(app, root);
  const audio = createAudio(app);

  const frames = (count) => new Promise((resolve) => {
    const step = () => (count-- > 0 ? requestAnimationFrame(step) : resolve());
    step();
  });
  const samples = [];
  let last = performance.now();

  function loop(now) {
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    mock.frame(dt, { update(step) {
      const begin = performance.now();
      ui.update(step);
      samples.push(performance.now() - begin);
      if (samples.length > 300) samples.shift();
    } });
    requestAnimationFrame(loop);
  }

  window.t = {
    app, ui, audio, mock,
    set: (values) => Object.entries(values).forEach(([path, value]) => app.set(path, value)),
    load: (fraction, label) => ui.setLoading(fraction, label),
    enter: () => { ui.setLoading(1); document.querySelector('.enter').click(); },
    jump({ position, target, fov }) { app.instant = true; app.flyTo({ position, target, fov, duration: 0 }).catch(() => {}); setTimeout(() => { app.instant = false; }, 100); },
    view: (id) => window.t.jump(VIEWS.find((view) => view.id === id)),
    key: (code) => window.dispatchEvent(new KeyboardEvent('keydown', { code, bubbles: true })),
    click: (selector) => document.querySelector(selector).click(),
    cost: () => ({ mean: samples.reduce((a, b) => a + b, 0) / samples.length, max: Math.max(...samples) }),
    frames,
  };
  requestAnimationFrame(loop);
  await frames(4);
  window.__ready = true;
}

main();
