import { h, button, isolate } from './dom.js';
import { icon } from './icons.js';
import { createWidgets } from './widgets.js';

const SENSOR_HEIGHT = 24;
const focalLength = (fov) => `${Math.round(SENSOR_HEIGHT / 2 / Math.tan((fov * Math.PI) / 360))} mm`;

export function createPhoto(app, bindings, commands) {
  const widgets = createWidgets(app, bindings);
  const grid = h('div.photo-grid', {}, h('i'), h('i'), h('i'), h('i'));
  const gridButton = button('line-button', '三分線', () => gridButton.setAttribute('aria-pressed', String(grid.classList.toggle('is-shown'))), { 'aria-pressed': 'false' });
  const strip = isolate(h('section.photo-strip', { 'aria-label': '攝影模式' },
    widgets.slider('焦距', 'fov', { min: 12, max: 100, step: 1, format: focalLength }),
    widgets.slider('曝光', 'exposure', { min: -3, max: 3, step: 0.1, format: (value) => `${widgets.signed(value)} EV` }),
    gridButton,
    button('shutter', '儲存影像', commands.screenshot, {}, icon('shutter')),
    button('line-button', '離開攝影模式', commands.togglePhoto, {}, '離開')));
  return { node: h('div.photo', {}, grid, strip) };
}
