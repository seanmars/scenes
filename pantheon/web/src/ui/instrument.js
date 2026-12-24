import { h, button, isolate, setText } from './dom.js';
import { icon } from './icons.js';
import { WEATHERS, clock, dateLabel, dayName } from './format.js';
import { createSunArc } from './sunarc.js';

const SPEEDS = [1, 5, 15, 60];

function nextSpeed(current) {
  return SPEEDS[(SPEEDS.findIndex((speed) => speed >= current - 0.01) + 1) % SPEEDS.length] ?? SPEEDS[0];
}

export function createInstrument(app, bindings, { drawer, commands }) {
  const arc = createSunArc(app, bindings);
  const time = h('span.clock-time');
  const date = button('clock-date', '選擇日期', () => drawer.toggle('sky'), {}, h('span'));
  const play = button('play', '播放或暫停時間', commands.toggleTime, {}, icon('play'));
  const speed = button('speed', '時間速度', () => app.set('timeScale', nextSpeed(app.state.timeScale)), {}, h('span'));
  const weatherName = h('span.weather-name');
  const weather = h('div.weather', { role: 'radiogroup', 'aria-label': '天氣' }, h('div.weather-icons', {}, WEATHERS.map(({ id, name }) => {
    const node = button('weather-icon', name, () => app.set('weather', id), { role: 'radio', title: name }, icon(id));
    bindings.watch('weather', (value) => node.setAttribute('aria-checked', String(value === id)));
    return node;
  })), weatherName);

  bindings.watch('playing', (value) => {
    play.replaceChildren(icon(value ? 'pause' : 'play'));
    play.setAttribute('aria-pressed', String(value));
  });
  bindings.watch('timeScale', (value) => setText(speed.firstChild, `1 秒 = ${value < 1 ? value.toFixed(1) : Math.round(value)} 分`));
  bindings.watch('weather', (value) => setText(weatherName, WEATHERS.find(({ id }) => id === value)?.name ?? ''));
  bindings.watch('day', (value) => setText(date.firstChild, [dateLabel(value), dayName(value)].filter(Boolean).join('  ')), Math.round);

  const node = isolate(h('section.instrument', { 'aria-label': '時間與天氣' },
    h('div.clock', {}, play, h('div.clock-face', {}, time, h('div.clock-meta', {}, date, speed))),
    arc.node,
    weather));

  return {
    node,
    updateFrame: () => arc.update(),
    updateText: () => setText(time, clock(app.state.hour)),
  };
}
