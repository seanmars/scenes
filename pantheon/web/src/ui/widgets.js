import { h, button, setText } from './dom.js';
import { signed } from './format.js';

const LOG_STEPS = 400;

function createScale({ min, max, step, log }) {
  if (!log) return { attributes: { min, max, step }, toValue: Number, toPosition: (value) => value, toFraction: (value) => (value - min) / (max - min) };
  const toFraction = (value) => Math.log(Math.max(min, value) / min) / Math.log(max / min);
  return {
    attributes: { min: 0, max: LOG_STEPS, step: 1 },
    toValue: (position) => Math.max(min, Math.round((min * (max / min) ** (position / LOG_STEPS)) / step) * step),
    toPosition: (value) => toFraction(value) * LOG_STEPS,
    toFraction,
  };
}

export function createWidgets(app, bindings) {
  const slider = (label, path, { min, max, step, log = false, format = String }) => {
    let dragging = false;
    const scale = createScale({ min, max, step, log });
    const output = h('output');
    const input = h('input', {
      type: 'range', ...scale.attributes, 'aria-label': label,
      oninput: () => { app.set(path, scale.toValue(input.value)); show(scale.toValue(input.value)); },
      onpointerdown: () => { dragging = true; },
      onpointerup: () => { dragging = false; input.blur(); },
      onpointercancel: () => { dragging = false; },
    });
    const show = (value) => {
      setText(output, format(value));
      input.setAttribute('aria-valuetext', format(value));
      input.style.setProperty('--fill', `${scale.toFraction(value) * 100}%`);
    };
    bindings.watch(path, (value) => {
      if (!dragging) input.value = scale.toPosition(value);
      show(value);
    });
    return h('label.slider', {}, h('span', { text: label }), output, input);
  };

  const toggle = (label, path, { note, key } = {}) => {
    const node = button('toggle', label, () => app.set(path, node.getAttribute('aria-checked') !== 'true'), { role: 'switch' },
      h('span.toggle-text', {}, h('span', { text: label }), note && h('small', { text: note })),
      key && h('kbd', { text: key }),
      h('i'));
    bindings.watch(path, (value) => node.setAttribute('aria-checked', String(Boolean(value))));
    return node;
  };

  const choice = (label, path, options, { compact = false } = {}) => {
    const nodes = options.map((option) => button('option', option.name, () => app.set(path, option.id), { role: 'radio' }, option.icon ?? null, h('span', { text: option.name })));
    bindings.watch(path, (value) => nodes.forEach((node, k) => node.setAttribute('aria-checked', String(options[k].id === value))));
    return h(compact ? 'div.choice.compact' : 'div.choice', { role: 'radiogroup', 'aria-label': label }, !compact && h('span.choice-label', { text: label }), h('div.choice-options', {}, nodes));
  };

  return { slider, toggle, choice, signed };
}
