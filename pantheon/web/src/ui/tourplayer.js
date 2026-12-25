import { h, button, isolate, setText } from './dom.js';
import { icon } from './icons.js';
import { TOURS } from '../content/index.js';
import { readPath } from './bindings.js';

const RESTORED = ['era', 'section.on', 'section.axis', 'section.offset', 'overlays.sphere', 'overlays.dims', 'overlays.axes', 'overlays.sunpath', 'lights.flood', 'lights.interior', 'lights.auto', 'playing', 'timeScale', 'weather'];

export function createTourPlayer(app, commands, { onChange }) {
  let tour = null;
  let index = 0;
  let elapsed = 0;
  let paused = false;
  let saved = {};
  let flight = 0;

  const count = h('span.tour-count');
  const title = h('h2');
  const caption = h('p.tour-caption', { 'aria-live': 'polite' });
  const bar = h('i');
  const pause = button('icon-button', '暫停或繼續導覽', () => setPaused(!paused), {}, icon('pause'));
  const node = isolate(h('section.tour-player', { 'aria-label': '導覽', inert: true },
    h('div.tour-head', {}, count, title),
    caption,
    h('div.tour-progress', {}, bar),
    h('div.tour-controls', {},
      button('icon-button', '上一站', () => go(index - 1), {}, icon('prev')), pause,
      button('icon-button', '下一站', () => go(index + 1), {}, icon('next')),
      button('line-button', '結束導覽', () => stop()))));

  const publish = () => app.set('tour', tour ? { id: tour.id, step: index, paused } : null);

  function setPaused(value) {
    if (!tour || paused === value) return;
    paused = value;
    pause.replaceChildren(icon(paused ? 'play' : 'pause'));
    node.classList.toggle('is-paused', paused);
    if (!paused && elapsed === 0) flyToStep();
    publish();
  }

  function flyToStep() {
    flight += 1;
    const id = flight;
    commands.fly(tour.steps[index]).catch(() => {
      if (id === flight && tour) setPaused(true);
    });
  }

  function go(next) {
    if (!tour || next < 0) return;
    if (next >= tour.steps.length) {
      stop();
      return;
    }
    const reached = next < index ? tour.steps.slice(0, next + 1) : [tour.steps[next]];
    index = next;
    elapsed = 0;
    const step = tour.steps[index];
    setText(count, `${index + 1} / ${tour.steps.length}`);
    setText(title, step.title);
    setText(caption, step.caption);
    caption.classList.remove('is-fresh');
    void caption.offsetWidth;
    caption.classList.add('is-fresh');
    commands.applyAll(Object.assign({}, ...reached.map(({ set }) => set)));
    paused = false;
    pause.replaceChildren(icon('pause'));
    node.classList.remove('is-paused');
    flyToStep();
    publish();
    onChange(step.hotspot ?? null);
  }

  function start(id) {
    if (!tour) saved = Object.fromEntries(RESTORED.map((path) => [path, readPath(app.state, path)]));
    tour = TOURS.find((entry) => entry.id === id);
    node.classList.add('is-open');
    node.inert = false;
    go(0);
  }

  function stop() {
    if (!tour) return;
    tour = null;
    flight += 1;
    node.classList.remove('is-open');
    node.inert = true;
    commands.applyAll(saved);
    publish();
    onChange(null);
  }

  function update(dt) {
    if (!tour || paused) return;
    elapsed += dt;
    const { seconds } = tour.steps[index];
    bar.style.transform = `scaleX(${Math.min(1, elapsed / seconds).toFixed(4)})`;
    if (elapsed >= seconds) go(index + 1);
  }

  return { node, start, stop, update, togglePause: () => setPaused(!paused), get active() { return tour !== null; } };
}
