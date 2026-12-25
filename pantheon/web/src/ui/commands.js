import { VIEWS, HOTSPOTS } from '../content/index.js';
import { WEATHERS } from './format.js';
import { routeBetween, routeLength } from './route.js';

const WIDEST_FOV = 96;
const PHONE_WIDTH = 760;
const CARD_SHIFT = 0.22;

function fovForScreen(fov) {
  const aspect = innerWidth / innerHeight;
  if (aspect >= 1) return fov;
  return Math.min(WIDEST_FOV, (Math.atan(Math.tan((fov * Math.PI) / 360) / aspect) * 360) / Math.PI);
}

function aimAboveCard({ position, target, fov }) {
  if (innerWidth > PHONE_WIDTH) return { position, target, fov };
  const [dx, dy, dz] = target.map((value, axis) => value - position[axis]);
  const flat = Math.hypot(dx, dz);
  const pitch = Math.max(-1.5, Math.atan2(dy, flat) - (fovForScreen(fov) * CARD_SHIFT * Math.PI) / 180);
  return { position, target: [target[0], position[1] + Math.tan(pitch) * flat, target[2]], fov };
}

const asArray = (point) => (Array.isArray(point) ? point : [point.x, point.y, point.z]);

export function createCommands(app, notify) {
  const fly = ({ position, target, fov }) => {
    const from = asArray(app.camera.position);
    const path = routeBetween(from, position);
    const duration = Math.min(9, Math.max(1.6, 1.2 + Math.sqrt(routeLength(from, path, position)) * 0.62));
    return Promise.resolve(app.flyTo({ position, target, fov: fovForScreen(fov), duration, ...(path.length ? { path } : {}) }));
  };

  const flip = (path, label) => {
    const value = !path.split('.').reduce((node, key) => node[key], app.state);
    app.set(path, value);
    notify(`${label}: ${value ? '開' : '關'}`);
  };

  const showEra = (era) => {
    if (!era || era === app.state.era) return;
    app.set('era', era);
    notify('切換到今日');
  };

  const applyAll = (values = {}) => {
    for (const [path, value] of Object.entries(values)) app.set(path, value);
  };

  return {
    fly,
    applyAll,
    goView(index) {
      const view = VIEWS[index];
      if (!view) return;
      showEra(view.era);
      notify(`${index + 1}  ${view.title}`);
      fly(view).catch(() => {});
    },
    goHotspot(id) {
      const { view, era } = HOTSPOTS.find((point) => point.id === id);
      showEra(era);
      fly(aimAboveCard(view)).catch(() => {});
    },
    toggleTime: () => app.set('playing', !app.state.playing),
    nextWeather() {
      const next = WEATHERS[(WEATHERS.findIndex(({ id }) => id === app.state.weather) + 1) % WEATHERS.length];
      app.set('weather', next.id);
      notify(`天氣: ${next.name}`);
    },
    toggleMode() {
      const mode = app.state.mode === 'fly' ? 'walk' : 'fly';
      app.set('mode', mode);
      notify(mode === 'fly' ? '自由飛行' : '步行');
    },
    toggleSection: () => flip('section.on', '剖面'),
    toggleSphere: () => flip('overlays.sphere', '內切球'),
    toggleHotspots: () => flip('layers.hotspots', '解說點'),
    toggleMute: () => flip('muted', '靜音'),
    togglePhoto: () => app.set('photo', !app.state.photo),
    screenshot() {
      app.screenshot();
      notify('影像已儲存');
    },
    toggleFullscreen() {
      if (document.fullscreenElement) document.exitFullscreen();
      else document.documentElement.requestFullscreen?.().catch(() => notify('瀏覽器不允許全螢幕'));
    },
  };
}
