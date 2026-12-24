import { createSharedUniforms, createLineSet, createLabelSet, loadLabelFont } from './overlay-lines.js';
import { drawSphere, drawDimensions, drawAxes, drawSunDay, drawNoonLine, drawBeam } from './overlay-drawings.js';

const DRAW_TIME = 1.8;
const FADE_TIME = 0.45;
const SUN_STEP = 0.02;

function createSheet(THREE, shared, capacity, rows, labelHidden = 0) {
  const own = { uReveal: { value: 0 }, uOpacity: { value: 0 }, uLabelHidden: { value: labelHidden } };
  const lines = createLineSet(THREE, shared, own, capacity);
  const labels = createLabelSet(THREE, shared, own, rows);
  const group = new THREE.Group();
  group.add(lines.mesh, labels.mesh);
  group.visible = false;
  let isOn = false;

  return {
    group, lines, labels,
    draw(paint) {
      const texts = [];
      lines.clear();
      paint(lines, texts);
      lines.commit();
      labels.set(texts);
    },
    show(value) {
      if (value && !isOn && own.uOpacity.value < 0.05) own.uReveal.value = 0;
      isOn = value;
    },
    animate(dt) {
      own.uOpacity.value = Math.min(1, Math.max(0, own.uOpacity.value + (isOn ? dt : -dt) / FADE_TIME));
      if (isOn) own.uReveal.value = Math.min(1.001, own.uReveal.value + (dt / DRAW_TIME) * (1.35 - own.uReveal.value * 0.7));
      group.visible = own.uOpacity.value > 0.001;
    },
  };
}

function interfaceUnit() {
  return Math.min(25, Math.max(13, 8 + innerWidth * 0.0042)) / 14.5;
}

export function createOverlays(THREE, app) {
  const uniforms = createSharedUniforms(THREE);
  const group = new THREE.Group();
  group.name = 'overlays';
  const sheets = {
    sphere: createSheet(THREE, uniforms, 1600, 2),
    dims: createSheet(THREE, uniforms, 128, 4),
    axes: createSheet(THREE, uniforms, 640, 3),
    sunpath: createSheet(THREE, uniforms, 720, 7, 0.22),
  };
  const beam = createSheet(THREE, uniforms, 240, 2, 0.8);
  sheets.sphere.draw(drawSphere);
  sheets.dims.draw(drawDimensions);
  sheets.axes.draw(drawAxes);
  group.add(...Object.values(sheets).map((sheet) => sheet.group), beam.group);

  let drawnDay = -1;
  let drawnSun = { azimuth: NaN, elevation: NaN };
  let spotText = '';
  const wasOn = {};

  function redrawLabels() {
    for (const sheet of [...Object.values(sheets), beam]) sheet.labels.redraw();
  }

  function updateSun() {
    const day = Math.round(app.state.day);
    if (day !== drawnDay) {
      drawnDay = day;
      sheets.sunpath.draw((pen, labels) => {
        drawSunDay(pen, labels, day);
        drawNoonLine(pen, labels);
      });
    }
    const { azimuth, elevation } = app.sun;
    if (Math.abs(azimuth - drawnSun.azimuth) < SUN_STEP && Math.abs(elevation - drawnSun.elevation) < SUN_STEP) return;
    drawnSun = { azimuth, elevation };
    beam.lines.clear();
    const label = drawBeam(beam.lines, drawnSun);
    beam.lines.commit();
    const text = label ? label.text : '';
    if (text !== spotText) beam.labels.set(label ? [label] : []);
    else if (label) beam.labels.move(label.position);
    spotText = text;
  }

  function update(dt, camera) {
    const { overlays } = app.state;
    for (const [name, sheet] of Object.entries(sheets)) {
      if (overlays[name] && !wasOn[name]) loadLabelFont().then(redrawLabels);
      wasOn[name] = overlays[name];
      sheet.show(Boolean(overlays[name]));
      sheet.animate(dt);
    }
    beam.show(Boolean(overlays.sunpath));
    beam.animate(dt);
    if (sheets.sunpath.group.visible) updateSun();
    group.visible = beam.group.visible || Object.values(sheets).some((sheet) => sheet.group.visible);
    if (!group.visible) return;
    if (camera) {
      uniforms.uCameraNear.value = camera.near;
      uniforms.uCameraFar.value = camera.far;
    }
    if (uniforms.uResolution.value.x <= 1) uniforms.uResolution.value.set(innerWidth * devicePixelRatio, innerHeight * devicePixelRatio);
    uniforms.uPixelRatio.value = uniforms.uResolution.value.y / innerHeight;
    uniforms.uLabelScale.value = uniforms.uPixelRatio.value * interfaceUnit();
    uniforms.uHasDepth.value = uniforms.uSceneDepth.value ? 1 : 0;
  }

  return { group, update, uniforms };
}
