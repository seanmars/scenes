import { h, button, isolate, setText } from './dom.js';
import { TABS } from './drawer.js';

export function createToast() {
  const node = h('p.toast', { role: 'status' });
  let timer = 0;
  const show = (message) => {
    setText(node, message);
    node.classList.add('is-shown');
    clearTimeout(timer);
    timer = setTimeout(() => node.classList.remove('is-shown'), 1500);
  };
  return { node, show };
}

export function createHints() {
  const hint = (keys, text) => h('span', {}, keys.map((key) => h('kbd', { text: key })), text);
  return h('p.hints', {}, h('span.for-keyboard', {}, hint(['拖曳', '點一下'], '轉動視角'), hint(['W', 'A', 'S', 'D'], '移動'), hint(['Space', 'Shift'], '升降'), hint(['滾輪'], '遠近'), hint(['Esc'], '放開滑鼠'), hint(['H'], '說明')),
    h('span.for-touch', {}, hint(['左半邊'], '移動'), hint(['右半邊'], '轉動視角'), hint(['兩指'], '遠近')));
}

export function createEraSwitch(app, bindings) {
  const names = [['today', '今日'], ['antiquity', '西元 126 年']];
  const nodes = names.map(([id, name]) => button('era-option', name, () => app.set('era', id), { role: 'radio' }));
  bindings.watch('era', (value) => nodes.forEach((node, k) => node.setAttribute('aria-checked', String(names[k][0] === value))));
  const note = h('small', { text: '復原假說' });
  bindings.watch('era', (value) => note.classList.toggle('is-shown', value === 'antiquity'));
  return isolate(h('div.era', { role: 'radiogroup', 'aria-label': '場景年代' }, nodes, note));
}

export function createToolbar(app, bindings, { drawer, commands, help }) {
  const tabs = TABS.map((tab) => {
    const node = button('tab', tab.name, () => drawer.toggle(tab.id));
    drawer.onChange((current) => node.setAttribute('aria-pressed', String(current === tab.id)));
    return node;
  });
  const tool = (label, key, action, path, isOn = Boolean) => {
    const node = button('tool', label, action, {}, h('span', { text: label }), h('kbd', { text: key }));
    if (path) bindings.watch(path, (value) => node.setAttribute('aria-pressed', String(isOn(value))));
    return node;
  };
  const tools = [
    tool('剖面', 'X', commands.toggleSection, 'section.on'),
    tool('內切球', 'M', commands.toggleSphere, 'overlays.sphere'),
    tool('解說點', 'L', commands.toggleHotspots, 'layers.hotspots'),
    tool('步行', 'G', commands.toggleMode, 'mode', (value) => value === 'walk'),
    tool('攝影', 'U', commands.togglePhoto, 'photo'),
    tool('說明', 'H', help.toggle),
  ];
  const sound = button('tool', '聲音', commands.toggleMute, {}, h('span', { text: '聲音' }));
  bindings.watch('muted', (value) => sound.setAttribute('aria-pressed', String(!value)));
  return isolate(h('nav.toolbar', { 'aria-label': '工具' }, h('div.tabs', {}, tabs), h('div.tools', {}, tools.slice(0, 4), sound, tools.slice(4))));
}
