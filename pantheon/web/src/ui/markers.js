import { h, button } from './dom.js';
import { HOTSPOTS } from '../content/index.js';

const INDOOR_PLACES = new Set(['rotunda', 'exedra']);
const INDOOR_GROUPS = new Set(['圓廳', '祭壇與陵墓', '穹頂']);
const IN_PIAZZA = new Set(['fountain']);
const AIM_RADIUS = 90;
const MAX_DISTANCE = 130;
const CUT_MARGIN = 1.5;

function isCutAway({ position }, { on, axis, offset }) {
  return on && position['xyz'.indexOf(axis)] > offset + CUT_MARGIN;
}

function belongsHere(point, app) {
  if (point.era && point.era !== app.state.era) return false;
  if (IN_PIAZZA.has(point.id) && (app.state.era === 'antiquity' || app.state.section.on || !app.state.layers.surroundings)) return false;
  if (isCutAway(point, app.state.section)) return false;
  if (app.state.section.on || app.camera.place === 'passage' || app.camera.place === 'portico') return true;
  return INDOOR_PLACES.has(app.camera.place) === INDOOR_GROUPS.has(point.group);
}

export function createMarkers(app, { openHotspot }) {
  const entries = HOTSPOTS.map((point) => {
    const node = button('marker', `${point.number}. ${point.title}`, () => openHotspot(point.id), { tabindex: -1 }, h('b', { text: String(point.number) }), h('span', { text: point.title }));
    return { point, node, shown: false, x: NaN, y: NaN };
  });
  const layer = h('div.markers', {}, entries.map((entry) => entry.node));
  let aimed = null;
  let active = null;

  function show(entry, visible) {
    if (entry.shown === visible) return;
    entry.shown = visible;
    entry.node.classList.toggle('is-shown', visible);
  }

  function move(entry, { x, y }) {
    if (Math.abs(entry.x - x) < 0.25 && Math.abs(entry.y - y) < 0.25) return;
    entry.x = x;
    entry.y = y;
    entry.node.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0)`;
  }

  function setAimed(entry) {
    if (aimed === entry) return;
    aimed?.node.classList.remove('is-aimed');
    aimed = entry;
    aimed?.node.classList.add('is-aimed');
  }

  function update(enabled) {
    let best = null;
    let bestDistance = AIM_RADIUS;
    const [cx, cy] = [layer.clientWidth / 2, layer.clientHeight / 2];
    for (const entry of entries) {
      if (!enabled || !belongsHere(entry.point, app)) {
        show(entry, false);
        continue;
      }
      const spot = app.project(entry.point.position);
      const visible = spot.visible && !spot.occluded && spot.distance < MAX_DISTANCE;
      show(entry, visible);
      if (!visible) continue;
      move(entry, spot);
      const reach = Math.hypot(spot.x - cx, spot.y - cy);
      if (reach < bestDistance) [best, bestDistance] = [entry, reach];
    }
    setAimed(app.state.pointerLocked ? best : null);
  }

  return {
    layer,
    update,
    get aimed() { return aimed?.point.id ?? null; },
    setActive(id) {
      active?.node.classList.remove('is-active');
      active = entries.find((entry) => entry.point.id === id) ?? null;
      active?.node.classList.add('is-active');
    },
  };
}
