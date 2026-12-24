import { h, button } from './dom.js';
import { icon } from './icons.js';

const STICK_REACH = 52;
const DEAD_ZONE = 0.12;
const TAP_TRAVEL = 10;

export function createTouch(app) {
  const knob = h('i');
  const stick = h('div.stick', {}, knob);
  const surface = h('div.touch-surface');
  const pointers = new Map();
  let pinch = 0;

  const hold = (label, name, direction) => {
    const node = button('lift', label, () => {}, {}, icon(name));
    const set = (value) => { app.input.move.y = value; };
    node.addEventListener('pointerdown', (event) => { event.stopPropagation(); set(direction); });
    for (const type of ['pointerup', 'pointercancel', 'pointerleave']) node.addEventListener(type, () => set(0));
    return node;
  };
  const node = h('div.touch', {}, surface, stick, h('div.lifts', {}, hold('上升', 'up', 1), hold('下降', 'down', -1)));

  function moveStick(pointer) {
    const [dx, dy] = [pointer.x - pointer.startX, pointer.y - pointer.startY];
    const reach = Math.min(1, Math.hypot(dx, dy) / STICK_REACH);
    const angle = Math.atan2(dy, dx);
    const strength = reach < DEAD_ZONE ? 0 : (reach - DEAD_ZONE) / (1 - DEAD_ZONE);
    knob.style.transform = `translate(${Math.cos(angle) * reach * STICK_REACH}px,${Math.sin(angle) * reach * STICK_REACH}px)`;
    app.input.move.x = Math.cos(angle) * strength;
    app.input.move.z = -Math.sin(angle) * strength;
  }

  function releaseStick() {
    stick.classList.remove('is-held');
    knob.style.transform = '';
    app.input.move.x = 0;
    app.input.move.z = 0;
  }

  const lookers = () => [...pointers.values()].filter((pointer) => pointer.role === 'look');
  const spread = ([a, b]) => Math.hypot(a.x - b.x, a.y - b.y);

  function turnStillFingerIntoLook() {
    for (const pointer of pointers.values()) {
      if (pointer.role !== 'move' || Math.hypot(pointer.x - pointer.startX, pointer.y - pointer.startY) > TAP_TRAVEL) continue;
      pointer.role = 'look';
      releaseStick();
    }
  }

  surface.addEventListener('pointerdown', (event) => {
    surface.setPointerCapture(event.pointerId);
    turnStillFingerIntoLook();
    const isMove = event.clientX < innerWidth / 2 && pointers.size === 0;
    pointers.set(event.pointerId, { role: isMove ? 'move' : 'look', x: event.clientX, y: event.clientY, startX: event.clientX, startY: event.clientY });
    if (isMove) {
      stick.style.left = `${event.clientX}px`;
      stick.style.top = `${event.clientY}px`;
      stick.classList.add('is-held');
    }
    if (lookers().length === 2) pinch = spread(lookers());
  });

  surface.addEventListener('pointermove', (event) => {
    const pointer = pointers.get(event.pointerId);
    if (!pointer) return;
    const [dx, dy] = [event.clientX - pointer.x, event.clientY - pointer.y];
    pointer.x = event.clientX;
    pointer.y = event.clientY;
    if (lookers().length === 2) {
      const next = spread(lookers());
      if (pinch > 0) app.input.zoom(pinch / next);
      pinch = next;
    } else if (pointer.role === 'move') moveStick(pointer);
    else app.input.look(dx, dy);
  });

  const release = (event) => {
    if (pointers.get(event.pointerId)?.role === 'move') releaseStick();
    pointers.delete(event.pointerId);
    pinch = 0;
  };
  surface.addEventListener('pointerup', release);
  surface.addEventListener('pointercancel', release);
  return { node };
}
