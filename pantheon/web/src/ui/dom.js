const SVG_NS = 'http://www.w3.org/2000/svg';

function applyProps(node, props) {
  for (const [key, value] of Object.entries(props)) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
    else if (key === 'text') node.textContent = value;
    else node.setAttribute(key, value === true ? '' : value);
  }
}

function build(node, props, children) {
  applyProps(node, props);
  node.append(...children.flat(Infinity).filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}

function parseTag(tag) {
  const [name, ...classes] = tag.split('.');
  return [name || 'div', classes.join(' ')];
}

export function h(tag, props = {}, ...children) {
  const [name, classes] = parseTag(tag);
  const node = document.createElement(name);
  if (classes) node.className = classes;
  return build(node, props, children);
}

export function s(tag, props = {}, ...children) {
  const [name, classes] = parseTag(tag);
  const node = document.createElementNS(SVG_NS, name);
  if (classes) node.setAttribute('class', classes);
  return build(node, props, children);
}

export function button(tag, label, action, props = {}, ...children) {
  return h(`button.${tag}`, {
    type: 'button',
    'aria-label': label,
    onclick: (event) => {
      action(event);
      if (event.detail > 0) event.currentTarget.blur();
    },
    ...props,
  }, ...(children.length ? children : [label]));
}

const ISOLATED_EVENTS = ['wheel', 'pointerdown', 'mousedown', 'mouseup', 'click', 'dblclick', 'touchstart', 'touchmove', 'contextmenu'];

export function isolate(node) {
  for (const type of ISOLATED_EVENTS) node.addEventListener(type, (event) => event.stopPropagation(), { passive: true });
  return node;
}

export function setText(node, value) {
  if (node.textContent !== value) node.textContent = value;
}
