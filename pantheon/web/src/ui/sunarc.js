import { h, s, setText } from './dom.js';
import { sunAt, sunTimes } from './astronomy.js';
import { clock } from './format.js';

const WIDTH = 960;
const HEIGHT = 74;
const HORIZON = 50;
const SCALE = 0.62;
const STEP = 0.25;

const toX = (hour) => (hour / 24) * WIDTH;
const toY = (elevation) => (elevation > 0 ? HORIZON - elevation * SCALE : HORIZON - elevation * SCALE * 0.42);

function curve(day, from, to) {
  const count = Math.max(2, Math.ceil((to - from) / STEP));
  return Array.from({ length: count + 1 }, (_, k) => {
    const hour = from + ((to - from) * k) / count;
    return `${k ? 'L' : 'M'}${toX(hour).toFixed(1)} ${toY(sunAt(day, hour).elevation).toFixed(1)}`;
  }).join('');
}

const mark = (name) => h(`span.arc-mark.${name}`, {}, h('b'), h('em'));

export function createSunArc(app, bindings) {
  let dragging = false;
  let shownHour = -1;
  const night = s('path.arc-night');
  const dayPath = s('path.arc-day');
  const area = s('path.arc-area');
  const ticks = s('path.arc-ticks', { d: Array.from({ length: 25 }, (_, k) => `M${toX(k)} ${HORIZON}v${k % 6 ? 4 : 8}`).join('') });
  const picture = s('svg', { viewBox: `0 0 ${WIDTH} ${HEIGHT}`, preserveAspectRatio: 'none', 'aria-hidden': 'true' }, area, s('path.arc-horizon', { d: `M0 ${HORIZON}H${WIDTH}` }), ticks, night, dayPath);
  const handle = h('i.arc-sun');
  const stem = h('i.arc-stem');
  const marks = { rise: mark('rise'), noon: mark('noon'), set: mark('set') };
  const input = h('input', {
    type: 'range', min: 0, max: 24, step: 1 / 60, 'aria-label': '一天中的時刻',
    oninput: () => { app.set('hour', Math.min(23.99, Number(input.value))); place(Number(input.value)); },
    onpointerdown: () => { dragging = true; },
    onpointerup: () => { dragging = false; input.blur(); },
    onpointercancel: () => { dragging = false; },
  });

  const node = h('div.arc', {}, picture, stem, handle, marks.rise, marks.noon, marks.set, input);

  function putMark(target, hour, name) {
    target.style.left = `${(hour / 24) * 100}%`;
    setText(target.firstChild, name);
    setText(target.lastChild, clock(hour));
  }

  function draw(day) {
    const { sunrise, sunset } = sunTimes(day);
    night.setAttribute('d', curve(day, 0, sunrise) + curve(day, sunset, 24));
    const daytime = curve(day, sunrise, sunset);
    dayPath.setAttribute('d', daytime);
    area.setAttribute('d', `${daytime}L${toX(sunset)} ${HORIZON}L${toX(sunrise)} ${HORIZON}Z`);
    putMark(marks.rise, sunrise, '日出');
    putMark(marks.noon, 12, '正午');
    putMark(marks.set, sunset, '日落');
    shownHour = -1;
  }

  function place(hour) {
    if (Math.abs(hour - shownHour) < 0.002) return;
    shownHour = hour;
    const { elevation } = sunAt(app.state.day, hour);
    const left = `${(hour / 24) * 100}%`;
    handle.style.left = left;
    handle.style.top = `${(toY(elevation) / HEIGHT) * 100}%`;
    handle.classList.toggle('is-night', elevation < -0.8);
    stem.style.left = left;
    input.setAttribute('aria-valuetext', clock(hour));
    if (!dragging) input.value = hour;
  }

  bindings.watch('day', (day) => { draw(day); place(app.state.hour); }, (day) => Math.round(day));
  return { node, update: () => place(app.state.hour) };
}
