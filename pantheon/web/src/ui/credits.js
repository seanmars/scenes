import { h } from './dom.js';

function describe({ people, reconstructed, completed }) {
  if (people) return people.map(({ name, licence }) => `${name}, ${licence}`).join(' + ') + (completed ? `, 補繪 ${Math.round(completed * 100)}%` : '');
  return reconstructed ? `重建示意圖, 原作: ${reconstructed}` : '重建示意';
}

function row(credit) {
  const [first, ...others] = credit.links ?? [];
  const link = (text, href) => h('a', { text, href, target: '_blank', rel: 'noopener noreferrer' });
  return h('li', {}, first ? link(credit.title, first) : h('span', { text: credit.title }), others.map((href, k) => link(` [${k + 2}]`, href)), h('small', { text: describe(credit) }));
}

export function createCredits(app) {
  const list = h('ul');
  app.on('ready', () => list.replaceChildren(...app.credits.map(row)));
  return h('details.credits', {},
    h('summary', { text: '圖片與雕像的來源' }),
    h('p.note', { text: '繪畫與碑文取自自由授權的照片, 經過裁切與校正. 雕像與浮雕依照片重建. 標示為重建的作品沒有可用的照片, 畫面依文獻與現場照片繪製.' }),
    list,
    h('p.note', { text: '其他石材, 金屬, 木料與織品的貼圖由本專案產生, 或取自 ambientCG 與 Poly Haven (CC0).' }));
}
