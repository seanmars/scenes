import { h, button, isolate, setText } from './dom.js';
import { icon } from './icons.js';
import { VIEWS, HOTSPOTS, TOURS, TIMELINE } from '../content/index.js';
import { DAY_PRESETS, WEATHERS, clock, dateLabel, monthOf, signed } from './format.js';
import { sunAt, sunTimes } from './astronomy.js';
import { createWidgets } from './widgets.js';
import { createCredits } from './credits.js';
import { ROTUNDA_R } from '../dims.json';

export const TABS = [
  { id: 'tours', name: '導覽', latin: 'ITINERA' },
  { id: 'points', name: '解說', latin: 'LOCI' },
  { id: 'history', name: '年表', latin: 'ANNALES' },
  { id: 'sky', name: '天光', latin: 'CAELVM ET LVX' },
  { id: 'survey', name: '測繪', latin: 'MENSVRAE' },
  { id: 'settings', name: '設定', latin: 'INSTRVMENTA' },
];

const SECTION_AXES = [
  { id: 'x', name: '縱剖面', offset: 0, range: [-30, 30], note: '沿入口軸線' },
  { id: 'z', name: '橫剖面', offset: 0, range: [-31, 51], note: '與入口軸線垂直' },
  { id: 'y', name: '平面', offset: 6, range: [0.5, 45], note: '水平切開' },
];

const EVIDENCE_KEYS = [['測量', 'measured'], ['文獻', 'written'], ['推測', 'assumed']];
export const evidenceClass = (kind) => EVIDENCE_KEYS.find(([name]) => name === kind)[1];

const heading = (text, note) => h('h3', {}, h('span', { text }), note && h('small', { text: note }));
const percent = (value) => `${Math.round(value * 100)} %`;

function toursPage({ commands, startTour }) {
  const tours = TOURS.map((tour) => h('article.tour', {},
    h('div', {}, h('h4', { text: tour.title }), h('p.latin', { text: tour.latin }), h('p', { text: tour.summary })),
    button('line-button', `開始: ${tour.title}`, () => startTour(tour.id), {}, `${tour.minutes} 分鐘`)));
  const views = VIEWS.map((view, index) => button('row', view.title, () => commands.goView(index), {},
    h('b', { text: String(index + 1) }), h('span', {}, h('strong', { text: view.title }), h('small', { text: view.note })), index < 9 ? h('kbd', { text: String(index + 1) }) : null));
  return [heading('導覽路線'), ...tours, heading('視角', '數字鍵 1 至 9'), h('div.rows', {}, views)];
}

function pointsPage({ widgets, openHotspot }) {
  const groups = [...new Set(HOTSPOTS.map((point) => point.group))];
  const isModern = (group) => HOTSPOTS.every((point) => point.group !== group || point.era === 'today');
  return [
    widgets.toggle('在畫面中標示解說點', 'layers.hotspots', { key: 'L' }),
    h('ul.evidence-key', { 'aria-label': '證據類別' }, EVIDENCE_KEYS.map(([name, kind]) => h(`li.${kind}`, {}, h('i'), h('span', { text: name })))),
    ...groups.flatMap((group) => [
      heading(group, isModern(group) ? '只在今日顯示' : ''),
      h('div.rows', {}, HOTSPOTS.filter((point) => point.group === group).map((point) => button('row', point.title, () => openHotspot(point.id), {},
        h('b', { text: String(point.number) }), h('span', {}, h('strong', { text: point.title }), h('small.latin', { text: point.latin }))))),
    ]),
  ];
}

function historyPage({ widgets, commands, openHotspot, app }) {
  const visit = (event) => {
    if (event.era) app.set('era', event.era);
    if (event.hotspot) openHotspot(event.hotspot);
    else if (event.view) commands.goView(VIEWS.findIndex((view) => view.id === event.view));
  };
  return [
    widgets.choice('場景年代', 'era', [{ id: 'today', name: '今日' }, { id: 'antiquity', name: '西元 126 年' }]),
    h('p.note', { text: '西元 126 年的外觀是復原假說. 彩色飾面, 銅瓦與山牆浮雕依現有證據推測.' }),
    h('ol.timeline', {}, TIMELINE.map((event) => h(event.uncertain ? 'li.uncertain' : 'li', {}, button('event', event.title, () => visit(event), {},
      h('time', { text: event.label }), h('strong', { text: event.title }), h('span', { text: event.text }))))),
    h('p.note', { text: '空心圓點表示年代仍有爭議.' }),
  ];
}

function almanac(app, bindings) {
  const cells = Object.fromEntries(['rise', 'set', 'noon', 'height', 'bearing', 'moon'].map((key) => [key, h('dd')]));
  const entry = (label, cell) => h('div', {}, h('dt', { text: label }), cell);
  bindings.watch('day', (day) => {
    const { sunrise, sunset } = sunTimes(day);
    setText(cells.rise, clock(sunrise));
    setText(cells.set, clock(sunset));
    setText(cells.noon, `${sunAt(day, 12).elevation.toFixed(1)}°`);
  }, Math.round);
  const update = () => {
    const sun = app.sun;
    setText(cells.height, `${signed(sun.elevation)}°`);
    setText(cells.bearing, `${sun.azimuth.toFixed(0)}°`);
    setText(cells.moon, `${Math.round(sun.moonPhase * 100)} %`);
  };
  return { node: h('dl.figures.almanac', {}, entry('日出', cells.rise), entry('日落', cells.set), entry('正午高度', cells.noon), entry('太陽高度', cells.height), entry('太陽方位', cells.bearing), entry('月面照亮', cells.moon)), update };
}

function skyPage({ app, widgets, bindings }) {
  const data = almanac(app, bindings);
  const presets = DAY_PRESETS.map(({ day, name }) => {
    const node = button('option', name, () => app.set('day', day), { role: 'radio' }, h('span', { text: name }), h('small', { text: `${monthOf(day).month}/${monthOf(day).date}` }));
    bindings.watch('day', (value) => node.setAttribute('aria-checked', String(Math.round(value) === day)), Math.round);
    return node;
  });
  const nodes = [
    heading('日期', '羅馬地方太陽時'),
    widgets.slider('一年中的日期', 'day', { min: 1, max: 365, step: 1, format: dateLabel }),
    h('div.choice-options', { role: 'radiogroup', 'aria-label': '重要日期' }, presets),
    data.node,
    widgets.slider('時間流速', 'timeScale', { min: 0.1, max: 120, step: 0.1, log: true, format: (value) => `1 秒 = ${value < 10 ? value.toFixed(1) : Math.round(value)} 分` }),
    heading('天氣'),
    widgets.choice('天氣', 'weather', WEATHERS.map(({ id, name }) => ({ id, name, icon: icon(id) })), { compact: true }),
    heading('光線'),
    widgets.toggle('入夜自動點燈', 'lights.auto', { note: '小堂的燈在今日全天點亮' }),
    widgets.slider('外部泛光燈', 'lights.flood', { min: 0, max: 1, step: 0.01, format: percent }),
    widgets.slider('室內燈光', 'lights.interior', { min: 0, max: 1, step: 0.01, format: percent }),
    widgets.slider('空氣中的光束', 'volumetric', { min: 0, max: 2, step: 0.05, format: percent }),
    widgets.slider('曝光補償', 'exposure', { min: -3, max: 3, step: 0.1, format: (value) => `${signed(value)} EV` }),
    widgets.slider('光暈', 'bloom', { min: 0, max: 1, step: 0.01, format: percent }),
  ];
  return { nodes, update: data.update };
}

function sectionControls({ app, widgets, bindings }) {
  const describe = ({ id }, offset) => (id === 'y' ? `離地 ${offset.toFixed(1)} m` : `${signed(offset)} m`);
  const sliders = SECTION_AXES.map((axis) => widgets.slider('切面位置', 'section.offset', { min: axis.range[0], max: axis.range[1], step: 0.1, format: (value) => describe(axis, value) }));
  const options = SECTION_AXES.map((axis) => {
    const node = button('option', axis.name, () => {
      app.set('section.axis', axis.id);
      app.set('section.offset', axis.offset);
      app.set('section.on', true);
    }, { role: 'radio' }, h('span', { text: axis.name }), h('small', { text: axis.note }));
    bindings.watch('section.axis', (value) => node.setAttribute('aria-checked', String(value === axis.id)));
    return node;
  });
  bindings.watch('section.axis', (value) => sliders.forEach((node, k) => { node.hidden = SECTION_AXES[k].id !== value; }));
  const body = h('div.section-body', {}, h('div.choice-options', { role: 'radiogroup', 'aria-label': '切面方向' }, options), sliders);
  bindings.watch('section.on', (value) => body.classList.toggle('is-off', !value));
  return [widgets.toggle('切開建築', 'section.on', { key: 'X', note: '顯示牆體厚度與內部空間' }), body];
}

function surveyPage(context) {
  const { widgets } = context;
  return [
    heading('剖面'),
    ...sectionControls(context),
    heading('測繪圖層'),
    widgets.toggle('內切球', 'overlays.sphere', { key: 'M', note: `直徑 ${(ROTUNDA_R * 2).toFixed(2)} m, 底點碰到地面` }),
    widgets.toggle('尺寸線', 'overlays.dims', { note: '內徑, 淨高, 總高, 柱高, 圓眼' }),
    widgets.toggle('平面軸線', 'overlays.axes', { note: '16 等分, 柱環, 真北方向' }),
    widgets.toggle('太陽路徑', 'overlays.sunpath', { note: '當日軌跡, 光束與落點' }),
    h('p.note', { text: '尺寸以模型為準. 模型依德戈代 1682 年立面圖, 德希奧平面圖與馬丁內斯 2015 年論文建立. 公布數值會因測量位置而有數公寸差異.' }),
  ];
}

function settingsPage({ app, widgets, bindings, commands, openHelp }) {
  const stats = h('p.note.stats');
  const nodes = [
    heading('移動'),
    widgets.choice('移動方式', 'mode', [{ id: 'fly', name: '自由飛行' }, { id: 'walk', name: '步行' }]),
    widgets.toggle('穿過牆壁', 'noclip', { note: '只在自由飛行時有效' }),
    widgets.slider('移動速度', 'speed', { min: 0.5, max: 40, step: 0.5, log: true, format: (value) => `${value.toFixed(1)} m/s` }),
    widgets.slider('視角寬度', 'fov', { min: 12, max: 100, step: 1, format: (value) => `${Math.round(value)}°` }),
    widgets.slider('滑鼠靈敏度', 'sensitivity', { min: 0.2, max: 3, step: 0.05, format: (value) => value.toFixed(2) }),
    widgets.toggle('反轉垂直視角', 'invertY'),
    heading('畫面', '貼圖大小在載入時決定'),
    widgets.choice('品質', 'quality', [{ id: 'auto', name: '自動' }, { id: 'low', name: '低' }, { id: 'medium', name: '中' }, { id: 'high', name: '高' }, { id: 'ultra', name: '極致' }]),
    widgets.toggle('周邊景物', 'layers.surroundings', { note: '噴泉, 路燈, 桌椅與樹木' }),
    heading('聲音'),
    widgets.toggle('靜音', 'muted'),
    widgets.slider('音量', 'volume', { min: 0, max: 1, step: 0.01, format: percent }),
    h('div.button-row', {}, button('line-button', '操作說明', openHelp), button('line-button', '全螢幕', commands.toggleFullscreen)),
    stats,
    createCredits(app),
  ];
  const update = () => {
    const { fps, triangles, drawCalls } = app.stats;
    setText(stats, `每秒 ${Math.round(fps)} 格, 三角形 ${(triangles / 1e6).toFixed(1)} 百萬, 繪製 ${Math.round(drawCalls)} 次`);
  };
  return { nodes, update };
}

export function createDrawer(app, bindings, context) {
  const shared = { app, bindings, widgets: createWidgets(app, bindings), ...context };
  const updaters = {};
  let current = null;

  const pages = Object.fromEntries(Object.entries({ tours: toursPage, points: pointsPage, history: historyPage, sky: skyPage, survey: surveyPage, settings: settingsPage }).map(([id, make]) => {
    const made = make(shared);
    if (made.update) updaters[id] = made.update;
    return [id, h('div.page', { 'data-page': id, hidden: true }, made.nodes ?? made)];
  }));
  const title = h('h2');
  const latin = h('p.latin');
  const node = isolate(h('aside.drawer', { 'aria-label': '面板', inert: true },
    h('header', {}, h('div', {}, title, latin), button('icon-button', '關閉面板', () => close(), {}, icon('close'))),
    h('div.pages', {}, Object.values(pages))));

  const listeners = [];
  const announce = () => listeners.forEach((listener) => listener(current));

  function open(id) {
    const tab = TABS.find((entry) => entry.id === id);
    current = id;
    for (const [key, page] of Object.entries(pages)) page.hidden = key !== id;
    setText(title, tab.name);
    setText(latin, tab.latin);
    node.classList.add('is-open');
    node.inert = false;
    node.querySelector('.pages').scrollTop = 0;
    updaters[id]?.();
    announce();
  }

  function close() {
    if (!current) return;
    current = null;
    node.classList.remove('is-open');
    node.inert = true;
    announce();
  }

  return {
    node, open, close,
    toggle: (id) => (current === id ? close() : open(id)),
    get current() { return current; },
    onChange: (listener) => listeners.push(listener),
    update: () => updaters[current]?.(),
  };
}
