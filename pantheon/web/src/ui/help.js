import { h, button, isolate } from './dom.js';
import { icon } from './icons.js';

const GROUPS = [
  ['移動', [
    ['W A S D', '前後左右移動'],
    ['Space / Shift', '上升 / 下降'],
    ['滑鼠', '拖曳或點一下畫面, 轉動視角'],
    ['滾輪', '拉近或拉遠'],
    ['方向鍵', '用鍵盤轉動視角'],
    ['G', '切換飛行與步行'],
  ]],
  ['觀察', [
    ['1 至 9', '前往指定視角'],
    ['L', '顯示或隱藏解說點'],
    ['E', '開啟畫面中央的解說'],
    ['X', '切開建築'],
    ['M', '顯示內切球'],
    ['T', '播放或暫停時間'],
    ['N', '下一種天氣'],
  ]],
  ['介面', [
    ['Tab', '開關面板'],
    ['U', '隱藏介面'],
    ['P', '儲存影像'],
    ['F', '全螢幕'],
    ['H', '開關這份說明'],
    ['Esc', '放開滑鼠, 關閉視窗'],
  ]],
];

const TOUCH = [['左半邊拖曳', '移動'], ['右半邊拖曳', '轉動視角'], ['兩指開合', '拉近或拉遠'], ['升降鍵', '上升或下降']];

const table = ([name, rows]) => h('section', {}, h('h3', { text: name }), h('dl', {}, rows.map(([key, text]) => h('div', {}, h('dt', {}, key.split(' / ').map((part) => h('kbd', { text: part }))), h('dd', { text })))));

export function createHelp() {
  let isOpen = false;
  const node = isolate(h('section.help', { role: 'dialog', 'aria-label': '操作說明', inert: true },
    h('div.help-sheet', {},
      h('header', {}, h('div', {}, h('h2', { text: '操作說明' }), h('p.latin', { text: 'QVOMODO MOVEARIS' })), button('icon-button', '關閉說明', () => set(false), {}, icon('close'))),
      h('div.help-grid.for-keyboard', {}, GROUPS.map(table)),
      h('div.help-grid.for-touch', {}, table(['觸控', TOUCH])))));
  node.addEventListener('click', (event) => { if (event.target === node) set(false); });

  function set(value) {
    isOpen = value;
    node.classList.toggle('is-open', value);
    node.inert = !value;
  }
  return { node, set, toggle: () => set(!isOpen), get isOpen() { return isOpen; } };
}
