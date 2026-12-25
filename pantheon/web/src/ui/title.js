import { h, s, button, setText } from './dom.js';
import { profilePoints, sectionPoints, toPath } from './drawing.js';
import { ROTUNDA_R } from '../dims.json';

const VIEW = { left: -60, top: -52, width: 100, height: 52.45 };
const TRACE_START = 0.45;

export function createTitle({ onEnter }) {
  const profile = s('path.title-profile', { d: toPath(profilePoints()) });
  const section = sectionPoints().map((points) => s('path.title-section', { d: toPath(points) }));
  const drawing = s('svg.title-drawing', { viewBox: `${VIEW.left} ${VIEW.top} ${VIEW.width} ${VIEW.height}`, 'aria-hidden': 'true' },
    profile, s('g.title-inner', {}, section, s('circle.title-sphere', { cy: -ROTUNDA_R, r: ROTUNDA_R })));
  const ground = h('i.title-ground');
  const status = h('p.title-status', { role: 'status' }, h('span', { text: '載入中' }), h('b', { text: '0 %' }));
  const enter = button('enter', '進入', onEnter, { disabled: true }, h('span', { text: '進入' }));

  const node = h('section.title-screen', {},
    h('div.title-block', {}, h('p.title-founder', { text: 'M·AGRIPPA·L·F·COS·TERTIVM·FECIT' }), h('h1', { text: 'PANTHEON' }), h('p.title-chinese', { text: '萬神殿' })),
    drawing, ground,
    h('div.title-foot', {},
      h('p.title-context', { text: '羅馬, 約西元 126 年. 世界最大的無鋼筋混凝土穹頂.' }),
      h('div.title-action', {}, status, enter)));

  function setProgress(fraction, label) {
    const value = Math.min(1, Math.max(0, fraction));
    ground.style.transform = `scaleX(${Math.min(1, value / TRACE_START)})`;
    profile.style.setProperty('--rest', `${(100 * (1 - Math.max(0, (value - TRACE_START) / (1 - TRACE_START)))).toFixed(2)}%`);
    if (label) setText(status.firstChild, label);
    setText(status.lastChild, `${Math.round(value * 100)} %`);
    node.classList.toggle('is-ready', value >= 1);
    enter.disabled = value < 1;
  }

  setProgress(0, '');
  return {
    node,
    setProgress,
    get isReady() { return !enter.disabled; },
    leave() {
      node.classList.add('is-leaving');
      node.inert = true;
      setTimeout(() => node.remove(), 1600);
    },
  };
}
