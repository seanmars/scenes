import { h, s, isolate, setText } from './dom.js';
import { PLAN_WALL, PLAN_STYLOBATE, PLAN_COLUMNS, isStandable } from './drawing.js';
import { AXIS_OFFSET, skyDirection } from './astronomy.js';
import { PLACES, directionName } from './format.js';

const CENTRE_Z = 10;
const RING = 50;
const EDGE = 62;

const polar = (radius, degrees) => [Math.sin((degrees * Math.PI) / 180) * radius, -Math.cos((degrees * Math.PI) / 180) * radius];

function compassTicks() {
  return Array.from({ length: 36 }, (_, k) => {
    const angle = k * 10 + AXIS_OFFSET;
    const [x0, y0] = polar(RING, angle);
    const [x1, y1] = polar(RING + (k % 9 ? 1.6 : 3.4), angle);
    return `M${x0.toFixed(2)} ${y0.toFixed(2)}L${x1.toFixed(2)} ${y1.toFixed(2)}`;
  }).join('');
}

function compassLetters() {
  return [['北', 0], ['東', 90], ['南', 180], ['西', 270]].map(([name, angle]) => {
    const [x, y] = polar(RING + 8, angle + AXIS_OFFSET);
    return s('text', { x: x.toFixed(2), y: y.toFixed(2), text: name });
  });
}

function clampToRing(x, y) {
  const reach = Math.hypot(x, y);
  return reach > RING - 3 ? [(x / reach) * (RING - 3), (y / reach) * (RING - 3), true] : [x, y, false];
}

export function createPlanMap(app, commands) {
  const cone = s('path.plan-cone');
  const visitor = s('g.plan-visitor', {}, cone, s('circle', { r: 1.9 }));
  const sun = s('g.plan-sun', {}, s('line', { x1: 0, y1: 0, x2: 0, y2: 0 }), s('circle', { r: 2.4 }));
  const drawing = s('svg', { viewBox: `${-EDGE} ${-EDGE} ${EDGE * 2} ${EDGE * 2}`, role: 'img', 'aria-label': '平面圖與目前位置' },
    s('circle.plan-ring', { r: RING }), s('path.plan-ticks', { d: compassTicks() }), ...compassLetters(),
    s('g', { transform: `translate(0 ${CENTRE_Z})` }, s('path.plan-wall', { d: PLAN_WALL }), s('path.plan-line', { d: PLAN_STYLOBATE }), ...PLAN_COLUMNS.map(([cx, cy]) => s('circle.plan-column', { cx: cx.toFixed(2), cy: cy.toFixed(2), r: 0.85 }))),
    sun, visitor);
  const place = h('strong');
  const latin = h('span.latin');
  const bearing = h('p.bearing');
  const node = isolate(h('section.plan', { 'aria-label': '位置' }, h('div.plan-text', {}, place, latin, bearing), h('div.plan-drawing', { title: '點一下平面圖, 移動到該處' }, drawing)));

  drawing.addEventListener('click', (event) => {
    const matrix = drawing.getScreenCTM().inverse();
    const spot = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix);
    const [x, z] = [-spot.x, -(spot.y - CENTRE_Z)];
    if (!isStandable(x, z)) return;
    const height = z > 50 || Math.hypot(x, z) > 30 ? 1.3 : 1.7;
    const aim = Math.hypot(x, z) < 20 ? [-x * 0.6, 9, -z * 0.6 - 4] : [0, 12, 10];
    commands.fly({ position: [x, height, z], target: aim, fov: 62 }).catch(() => {});
  });

  let last = '';
  function updateFrame() {
    const { position, heading, fov } = app.camera;
    const px = Array.isArray(position) ? position : [position.x, position.y, position.z];
    const [x, y, clamped] = clampToRing(-px[0], -px[2] + CENTRE_Z);
    const key = `${x.toFixed(1)} ${y.toFixed(1)} ${heading.toFixed(1)} ${Math.round(fov)}`;
    if (key === last) return;
    last = key;
    visitor.setAttribute('transform', `translate(${x.toFixed(2)} ${y.toFixed(2)}) rotate(${(heading + AXIS_OFFSET).toFixed(1)})`);
    visitor.classList.toggle('is-far', clamped);
    const spread = Math.tan((Math.min(110, fov * 1.45) * Math.PI) / 360) * 15;
    cone.setAttribute('d', `M0 0L${-spread.toFixed(2)} -15A${EDGE} ${EDGE} 0 0 1 ${spread.toFixed(2)} -15Z`);
  }

  function updateText() {
    const { heading, position } = app.camera;
    const info = PLACES[app.camera.place] ?? PLACES.air;
    const height = Array.isArray(position) ? position[1] : position.y;
    setText(place, info.title);
    setText(latin, info.latin);
    setText(bearing, `朝${directionName(heading)} ${Math.round(((heading % 360) + 360) % 360) % 360}°  標高 ${height.toFixed(1)} m`);
    const { azimuth, elevation } = app.sun;
    const [sx, , sz] = skyDirection(azimuth, 0);
    sun.classList.toggle('is-set', elevation < -0.8);
    sun.lastChild.setAttribute('cx', (-sx * RING).toFixed(2));
    sun.lastChild.setAttribute('cy', (-sz * RING).toFixed(2));
    sun.firstChild.setAttribute('x1', (-sx * (RING - 3)).toFixed(2));
    sun.firstChild.setAttribute('y1', (-sz * (RING - 3)).toFixed(2));
    sun.firstChild.setAttribute('x2', (-sx * (RING - 9)).toFixed(2));
    sun.firstChild.setAttribute('y2', (-sz * (RING - 9)).toFixed(2));
  }

  return { node, updateFrame, updateText };
}
