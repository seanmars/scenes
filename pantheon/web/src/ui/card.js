import { h, s, button, isolate, setText } from './dom.js';
import { icon } from './icons.js';
import { HOTSPOTS } from '../content/index.js';
import { evidenceClass } from './drawer.js';

export function createCard(app, commands, { onChange }) {
  let current = null;
  const number = h('span.card-number');
  const group = h('span.card-group');
  const title = h('h2');
  const latin = h('p.latin');
  const text = h('p.card-text');
  const figures = h('dl.figures');
  const evidence = h('ul.evidence');
  const action = button('line-button', '', () => { commands.applyAll(current.set); commands.goHotspot(current.id); }, {}, h('span'));
  const again = button('line-button', '移動到這裡', () => commands.goHotspot(current.id));
  const node = isolate(h('article.card', { 'aria-live': 'polite', inert: true },
    h('header', {}, number, group, button('icon-button', '關閉說明', () => close(), {}, icon('close'))),
    title, latin, text, figures, evidence,
    h('footer', {}, action, again, h('div.card-steps', {}, button('icon-button', '上一則解說', () => step(-1), {}, icon('prev')), button('icon-button', '下一則解說', () => step(1), {}, icon('next'))))));

  const line = s('path');
  const ring = s('circle', { r: 5 });
  const leader = s('svg.leader', { 'aria-hidden': 'true' }, line, ring);
  let box = null;
  let lastLeader = '';

  function fill(point) {
    setText(number, String(point.number));
    setText(group, point.group);
    setText(title, point.title);
    setText(latin, point.latin);
    setText(text, point.text);
    figures.replaceChildren(...point.figures.map(([label, value]) => h('div', {}, h('dt', { text: label }), h('dd', { text: value }))));
    evidence.replaceChildren(...point.evidence.map(([kind, note]) => h(`li.${evidenceClass(kind)}`, {}, h('b', { text: kind }), h('i'), h('span', { text: note }))));
    action.hidden = !point.set;
    setText(action.firstChild, point.action ?? '');
  }

  function open(id) {
    current = HOTSPOTS.find((point) => point.id === id);
    fill(current);
    node.classList.add('is-open');
    node.inert = false;
    node.scrollTop = 0;
    box = null;
    onChange(id);
  }

  function close() {
    if (!current) return;
    current = null;
    node.classList.remove('is-open');
    node.inert = true;
    leader.classList.remove('is-shown');
    onChange(null);
  }

  function step(delta) {
    const shown = HOTSPOTS.filter((point) => point === current || !point.era || point.era === app.state.era);
    const next = shown[(shown.indexOf(current) + delta + shown.length) % shown.length];
    open(next.id);
    commands.goHotspot(next.id);
  }

  function updateLeader() {
    if (!current) return;
    box ??= node.getBoundingClientRect();
    const spot = app.project(current.position);
    const wide = innerWidth > 760;
    const shown = wide && spot.visible && spot.x > box.right + 24;
    leader.classList.toggle('is-shown', shown);
    if (!shown) return;
    const top = box.top + 26;
    const key = `M${box.right} ${top}H${(box.right + 28).toFixed(1)}L${spot.x.toFixed(1)} ${spot.y.toFixed(1)}`;
    if (key === lastLeader) return;
    lastLeader = key;
    line.setAttribute('d', key);
    ring.setAttribute('cx', spot.x.toFixed(1));
    ring.setAttribute('cy', spot.y.toFixed(1));
  }

  const forgetBox = () => { box = null; };
  node.addEventListener('transitionend', forgetBox);
  return { node, leader, open, close, step, updateLeader, forgetBox, get current() { return current?.id ?? null; } };
}
