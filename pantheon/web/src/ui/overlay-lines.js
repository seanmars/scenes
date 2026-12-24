const DEPTH_GLSL = `
uniform sampler2D uSceneDepth;
uniform float uHasDepth, uCameraNear, uCameraFar, uHidden;
uniform vec2 uResolution;
float sceneDistance(vec2 uv) {
  float depth = texture2D(uSceneDepth, uv).r;
  return uCameraNear * uCameraFar / (uCameraFar - depth * (uCameraFar - uCameraNear));
}
float visibility(vec2 uv, float viewDistance, float hidden) {
  if (uHasDepth < .5) return 1.;
  float bias = .28 + viewDistance * .004;
  return mix(1., hidden, smoothstep(bias, bias * 2., viewDistance - sceneDistance(uv)));
}`;

const LINE_VERTEX = `
attribute vec2 aCorner;
attribute vec3 aStart, aEnd;
attribute vec4 aColor, aStyle;
attribute vec2 aSpan;
uniform vec2 uResolution;
uniform float uPixelRatio, uCameraNear;
varying vec4 vColor;
varying vec4 vLine;
varying vec2 vProgress;
varying float vDistance;
void main() {
  vec4 a = modelViewMatrix * vec4(aStart, 1.), b = modelViewMatrix * vec4(aEnd, 1.);
  float limit = -max(uCameraNear, .02) * 1.05;
  if (a.z > limit && b.z > limit) { gl_Position = vec4(2., 2., 2., 1.); return; }
  float first = a.z > limit ? (a.z - limit) / (a.z - b.z) : 0.;
  float last = b.z > limit ? (a.z - limit) / (a.z - b.z) : 1.;
  vec4 clipA = projectionMatrix * mix(a, b, first), clipB = projectionMatrix * mix(a, b, last);
  vec2 along = (clipB.xy / clipB.w - clipA.xy / clipA.w) * uResolution;
  vec2 direction = length(along) > 1e-4 ? normalize(along) : vec2(1., 0.);
  float halfWidth = max(aStyle.x * uPixelRatio * .5, .5);
  float reach = halfWidth + 1. + 2. * uPixelRatio;
  float t = mix(first, last, aCorner.x);
  gl_Position = mix(clipA, clipB, aCorner.x);
  gl_Position.xy += vec2(-direction.y, direction.x) * aCorner.y * reach * 2. / uResolution * gl_Position.w;
  vColor = aColor;
  vColor.a *= min(1., aStyle.x * uPixelRatio);
  vLine = vec4(aCorner.y * reach, halfWidth, aStyle.y, mix(aStyle.z, aStyle.w, t));
  vProgress = vec2(mix(aSpan.x, aSpan.y, t), 0.);
  vDistance = -mix(a.z, b.z, t);
}`;

const LINE_FRAGMENT = `
${DEPTH_GLSL}
uniform float uReveal, uOpacity, uPixelRatio;
varying vec4 vColor;
varying vec4 vLine;
varying vec2 vProgress;
varying float vDistance;
float dashes(float phase, float period) {
  if (period <= 0.) return 1.;
  float x = phase / period, w = fwidth(x), m = fract(x);
  float on = smoothstep(0., w, m) * (1. - smoothstep(.58, .58 + w, m));
  return mix(on, .5, clamp(w * 3. - .6, 0., 1.));
}
void main() {
  if (vProgress.x > uReveal) discard;
  float across = abs(vLine.x);
  float core = 1. - smoothstep(vLine.y - .5, vLine.y + .5, across);
  float halo = .42 * (1. - smoothstep(vLine.y, vLine.y + 2.2 * uPixelRatio, across));
  float seen = visibility(gl_FragCoord.xy / uResolution, vDistance, uHidden);
  float strength = vColor.a * uOpacity * dashes(vLine.w, vLine.z) * seen;
  float inkAlpha = halo * strength * seen * seen, coreAlpha = core * strength;
  float alpha = coreAlpha + inkAlpha * (1. - coreAlpha);
  if (alpha < .004) discard;
  gl_FragColor = vec4(mix(vec3(.05, .04, .03), vColor.rgb, coreAlpha / alpha), alpha);
}`;

const LABEL_VERTEX = `
${DEPTH_GLSL}
attribute vec2 aCorner;
attribute vec3 aAnchor;
attribute vec4 aRect, aBox;
uniform float uLabelScale, uLabelHidden;
varying vec2 vUv;
varying float vVisible;
void main() {
  vec4 view = modelViewMatrix * vec4(aAnchor, 1.);
  gl_Position = projectionMatrix * view;
  if (view.z > -uCameraNear) { gl_Position = vec4(2., 2., 2., 1.); return; }
  vVisible = visibility(gl_Position.xy / gl_Position.w * .5 + .5, -view.z, uLabelHidden);
  vVisible *= 1. - smoothstep(160., 240., -view.z);
  vec2 offset = floor((aBox.xy + aCorner * aBox.zw) * uLabelScale + .5);
  gl_Position.xy += offset * 2. / uResolution * gl_Position.w;
  vUv = vec2(mix(aRect.x, aRect.z, aCorner.x), mix(aRect.y, aRect.w, aCorner.y));
}`;

const LABEL_FRAGMENT = `
uniform sampler2D uAtlas;
uniform float uReveal, uOpacity;
varying vec2 vUv;
varying float vVisible;
void main() {
  vec4 ink = texture2D(uAtlas, vUv);
  float alpha = ink.a * uOpacity * vVisible * smoothstep(.55, 1., uReveal);
  if (alpha < .01) discard;
  gl_FragColor = vec4(ink.rgb, alpha);
}`;

const STRIDE = 18;
const ATLAS_SCALE = 3;
const ATLAS_WIDTH = 2048;
const FONT = '"Pantheon Serif", "Noto Serif TC", "PMingLiU", serif';

export function createSharedUniforms(THREE) {
  return {
    uSceneDepth: { value: null },
    uHasDepth: { value: 0 },
    uCameraNear: { value: 0.1 },
    uCameraFar: { value: 1000 },
    uResolution: { value: new THREE.Vector2(1, 1) },
    uPixelRatio: { value: 1 },
    uLabelScale: { value: 1 },
    uHidden: { value: 0.24 },
  };
}

function createMaterial(THREE, shared, own, vertexShader, fragmentShader) {
  const material = new THREE.ShaderMaterial({ vertexShader, fragmentShader, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, side: THREE.DoubleSide });
  material.uniforms = { ...shared, ...own };
  return material;
}

function createQuad(THREE, corners) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('aCorner', new THREE.BufferAttribute(new Float32Array(corners), 2));
  geometry.setIndex([0, 1, 2, 2, 1, 3]);
  geometry.instanceCount = 0;
  return geometry;
}

export function createLineSet(THREE, shared, own, capacity) {
  const data = new Float32Array(capacity * STRIDE);
  const buffer = new THREE.InstancedInterleavedBuffer(data, STRIDE);
  buffer.setUsage(THREE.DynamicDrawUsage);
  const geometry = createQuad(THREE, [0, -1, 0, 1, 1, -1, 1, 1]);
  [['aStart', 3, 0], ['aEnd', 3, 3], ['aColor', 4, 6], ['aStyle', 4, 10], ['aSpan', 2, 14]].forEach(([name, size, offset]) => {
    geometry.setAttribute(name, new THREE.InterleavedBufferAttribute(buffer, size, offset));
  });
  const mesh = new THREE.Mesh(geometry, createMaterial(THREE, shared, own, LINE_VERTEX, LINE_FRAGMENT));
  mesh.frustumCulled = false;
  let count = 0;

  function polyline(points, { color, width = 1.2, alpha = 1, dash = 0, from = 0, to = 1 }) {
    const lengths = [0];
    for (let k = 1; k < points.length; k += 1) lengths.push(lengths[k - 1] + Math.hypot(points[k][0] - points[k - 1][0], points[k][1] - points[k - 1][1], points[k][2] - points[k - 1][2]));
    const total = lengths.at(-1) || 1;
    for (let k = 1; k < points.length && count < capacity; k += 1) {
      const t0 = from + ((to - from) * lengths[k - 1]) / total;
      const t1 = from + ((to - from) * lengths[k]) / total;
      data.set([...points[k - 1], ...points[k], ...color, alpha, width, dash, lengths[k - 1], lengths[k], t0, t1], count * STRIDE);
      count += 1;
    }
  }

  return {
    mesh,
    clear: () => { count = 0; },
    polyline,
    commit() {
      geometry.instanceCount = count;
      buffer.needsUpdate = true;
    },
  };
}

function drawLabel(context, label, y) {
  const size = (label.size ?? 14) * ATLAS_SCALE;
  context.font = `500 ${size}px ${FONT}`;
  const width = Math.min(ATLAS_WIDTH, Math.ceil(context.measureText(label.text).width) + size * 0.8);
  const height = Math.ceil(size * 1.7);
  const baseline = y + height * 0.68;
  context.lineJoin = 'round';
  context.lineWidth = size * 0.3;
  context.strokeStyle = 'rgba(17,14,10,.62)';
  context.strokeText(label.text, size * 0.4, baseline);
  context.fillStyle = `rgb(${label.color.map((channel) => Math.round(channel * 255)).join(',')})`;
  context.fillText(label.text, size * 0.4, baseline);
  return { width, height };
}

export function createLabelSet(THREE, shared, own, rows) {
  const canvas = document.createElement('canvas');
  canvas.width = ATLAS_WIDTH;
  canvas.height = Math.ceil(rows * 24 * ATLAS_SCALE);
  const context = canvas.getContext('2d');
  const texture = new THREE.CanvasTexture(canvas);
  texture.generateMipmaps = true;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.premultiplyAlpha = false;
  const geometry = createQuad(THREE, [0, 0, 1, 0, 0, 1, 1, 1]);
  const mesh = new THREE.Mesh(geometry, createMaterial(THREE, shared, { ...own, uAtlas: { value: texture } }, LABEL_VERTEX, LABEL_FRAGMENT));
  mesh.frustumCulled = false;
  mesh.renderOrder = 1;
  let current = [];

  function pack(labels) {
    context.clearRect(0, 0, canvas.width, canvas.height);
    let [x, y, rowHeight] = [0, 0, 0];
    return labels.map((label) => {
      context.font = `500 ${(label.size ?? 14) * ATLAS_SCALE}px ${FONT}`;
      const estimate = context.measureText(label.text).width + (label.size ?? 14) * ATLAS_SCALE * 0.8;
      if (x + estimate > canvas.width) [x, y, rowHeight] = [0, y + rowHeight, 0];
      context.save();
      context.translate(x, 0);
      const box = drawLabel(context, label, y);
      context.restore();
      const placed = { x, y, ...box };
      x += box.width;
      rowHeight = Math.max(rowHeight, box.height);
      return placed;
    });
  }

  function set(labels) {
    current = labels;
    const boxes = pack(labels);
    const [anchors, rects, sizes] = [new Float32Array(labels.length * 3), new Float32Array(labels.length * 4), new Float32Array(labels.length * 4)];
    labels.forEach((label, k) => {
      const box = boxes[k];
      const [width, height] = [box.width / ATLAS_SCALE, box.height / ATLAS_SCALE];
      const [dx, dy] = label.offset ?? [0, 0];
      const shift = { left: 0, center: -width / 2, right: -width }[label.align ?? 'center'];
      anchors.set(label.position, k * 3);
      rects.set([box.x / canvas.width, 1 - (box.y + box.height) / canvas.height, (box.x + box.width) / canvas.width, 1 - box.y / canvas.height], k * 4);
      sizes.set([shift + dx, dy - height / 2, width, height], k * 4);
    });
    geometry.setAttribute('aAnchor', new THREE.InstancedBufferAttribute(anchors, 3));
    geometry.setAttribute('aRect', new THREE.InstancedBufferAttribute(rects, 4));
    geometry.setAttribute('aBox', new THREE.InstancedBufferAttribute(sizes, 4));
    geometry.instanceCount = labels.length;
    texture.needsUpdate = true;
  }

  function move(position) {
    const anchors = geometry.getAttribute('aAnchor');
    current[0].position = position;
    anchors.array.set(position);
    anchors.needsUpdate = true;
  }

  return { mesh, set, move, redraw: () => set(current) };
}

export function loadLabelFont() {
  return document.fonts.load('500 20px "Pantheon Serif"', '圓 0').catch(() => {});
}
