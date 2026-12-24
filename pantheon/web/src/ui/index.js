import rawStyle from './style.css';
import serif from '../../assets/fonts/serif.woff2';
import { h } from './dom.js';
import { createBindings } from './bindings.js';
import { createCommands } from './commands.js';
import { bindKeys } from './keys.js';
import { createTitle } from './title.js';
import { createInstrument } from './instrument.js';
import { createDrawer } from './drawer.js';
import { createPlanMap } from './planmap.js';
import { createMarkers } from './markers.js';
import { createCard } from './card.js';
import { createTourPlayer } from './tourplayer.js';
import { createHelp } from './help.js';
import { createPhoto } from './photo.js';
import { createTouch } from './touch.js';
import { createToast, createHints, createEraSwitch, createToolbar } from './chrome.js';
import { createPresence } from './presence.js';

const NARROW = 1100;
const TEXT_INTERVAL = 0.1;
const POLL_INTERVAL = 0.2;

const scaledStyle = rawStyle.replace(/(-?\d*\.?\d+)rem\b/g, 'calc(var(--unit) * $1)');
const fontFace = `@font-face{font-family:"Pantheon Serif";src:url(${serif}) format("woff2");font-weight:300 600;font-display:swap}`;

function releasePointer() {
  if (document.pointerLockElement) document.exitPointerLock();
}

function createParts(app, host, bindings) {
  const parts = { toast: createToast(), help: createHelp(), touch: createTouch(app) };
  const commands = createCommands(app, parts.toast.show);

  parts.openHotspot = (id) => {
    releasePointer();
    if (innerWidth < NARROW) parts.drawer.close();
    parts.card.open(id);
    commands.goHotspot(id);
  };
  const startTour = (id) => {
    parts.drawer.close();
    parts.card.close();
    parts.tour.start(id);
  };
  const showActive = (flag, isOn) => (id) => {
    parts.markers.setActive(id);
    host.classList.toggle(flag, isOn(id));
  };

  parts.commands = commands;
  parts.drawer = createDrawer(app, bindings, { commands, openHotspot: parts.openHotspot, startTour, openHelp: () => parts.help.set(true) });
  parts.markers = createMarkers(app, parts);
  parts.card = createCard(app, commands, { onChange: showActive('has-card', (id) => id !== null) });
  parts.tour = createTourPlayer(app, commands, { onChange: showActive('has-tour', () => parts.tour.active) });
  parts.plan = createPlanMap(app, commands);
  parts.instrument = createInstrument(app, bindings, parts);
  parts.photo = createPhoto(app, bindings, commands);
  return parts;
}

function layOut(app, host, bindings, parts, title) {
  host.append(
    parts.touch.node, parts.markers.layer, parts.card.leader, h('i.crosshair'),
    h('div.scrim.scrim-foot'), h('div.scrim.scrim-head'),
    h('div.head', {}, parts.plan.node, createEraSwitch(app, bindings)),
    h('div.foot', {}, createHints(), parts.instrument.node, createToolbar(app, bindings, parts)),
    parts.card.node, parts.tour.node, parts.drawer.node, parts.photo.node, parts.help.node, parts.toast.node, title.node,
  );
}

function createKeyActions(app, parts, wake) {
  const { commands, drawer, card, help, tour, markers } = parts;
  let lastTab = 'tours';
  drawer.onChange((current) => { lastTab = current ?? lastTab; });

  const escape = () => {
    if (help.isOpen) help.set(false);
    else if (card.current) card.close();
    else if (drawer.current) drawer.close();
    else if (tour.active) tour.stop();
    else if (app.state.photo) app.set('photo', false);
  };
  return {
    Digit: (index) => commands.goView(index),
    KeyH: () => { releasePointer(); help.toggle(); },
    KeyT: () => { commands.toggleTime(); wake(); },
    KeyN: commands.nextWeather,
    KeyG: commands.toggleMode,
    KeyX: commands.toggleSection,
    KeyM: commands.toggleSphere,
    KeyL: commands.toggleHotspots,
    KeyE: () => markers.aimed && parts.openHotspot(markers.aimed),
    KeyP: commands.screenshot,
    KeyU: commands.togglePhoto,
    KeyF: commands.toggleFullscreen,
    Tab: () => drawer.toggle(lastTab),
    Escape: escape,
  };
}

function followState(host, bindings, parts, wake) {
  const { drawer, card, help } = parts;
  drawer.onChange((current) => {
    host.classList.toggle('has-drawer', current !== null);
    if (current) releasePointer();
    if (current && innerWidth < NARROW) card.close();
    card.forgetBox();
    wake();
  });
  bindings.watch('photo', (value) => {
    host.classList.toggle('is-photo', Boolean(value));
    if (value) for (const close of [drawer.close, card.close, () => help.set(false)]) close();
    wake();
  });
  bindings.watch('pointerLocked', (value) => {
    host.classList.toggle('is-locked', Boolean(value));
    wake();
  });
}

function createUpdate(app, host, bindings, parts, presence) {
  let textTime = TEXT_INTERVAL;
  let pollTime = POLL_INTERVAL;

  function updateTexts() {
    parts.plan.updateText();
    parts.instrument.updateText();
    parts.drawer.update();
  }

  return function update(dt) {
    const isVisible = !host.classList.contains('is-title') && !app.state.photo;
    textTime += dt;
    pollTime += dt;
    parts.markers.update(isVisible && app.state.layers.hotspots && !parts.tour.active);
    parts.tour.update(dt);
    if (isVisible) parts.card.updateLeader();
    const isDue = textTime >= TEXT_INTERVAL;
    if (isDue) presence.update(textTime);
    if (isVisible && presence.isShown()) {
      parts.plan.updateFrame();
      parts.instrument.updateFrame();
      if (isDue) updateTexts();
    }
    if (isDue) textTime = 0;
    if (pollTime < POLL_INTERVAL) return;
    pollTime = 0;
    bindings.refresh();
  };
}

export function createUI(app, root) {
  const style = h('style', { text: fontFace + scaledStyle });
  const host = h('div.pantheon-ui.is-title');
  const bindings = createBindings(app);
  const parts = createParts(app, host, bindings);
  const presence = createPresence(app, host, () => parts.drawer.current !== null || parts.help.isOpen);

  function enter() {
    title.leave();
    host.classList.replace('is-title', 'has-hints');
    presence.wake();
    root.dispatchEvent(new CustomEvent('pantheon-enter', { bubbles: true }));
  }

  const title = createTitle({ onEnter: enter });
  layOut(app, host, bindings, parts, title);
  followState(host, bindings, parts, presence.wake);
  root.append(style, host);

  const isListening = ({ code }) => {
    if (host.classList.contains('is-title')) return false;
    return code !== 'Tab' || !parts.drawer.node.contains(document.activeElement);
  };
  const unbindKeys = bindKeys(createKeyActions(app, parts, presence.wake), isListening);
  const onEnterKey = ({ code }) => { if (code === 'Enter' && title.isReady && host.classList.contains('is-title')) enter(); };
  window.addEventListener('keydown', onEnterKey);
  window.addEventListener('resize', parts.card.forgetBox);
  app.on('change', bindings.refresh);
  app.on('loading', title.setProgress);
  app.on('ready', () => title.setProgress(1, '準備完成'));
  app.on('place', presence.announce);

  return {
    update: createUpdate(app, host, bindings, parts, presence),
    setLoading: title.setProgress,
    dispose() {
      unbindKeys();
      presence.dispose();
      window.removeEventListener('keydown', onEnterKey);
      window.removeEventListener('resize', parts.card.forgetBox);
      style.remove();
      host.remove();
    },
  };
}
