import * as THREE from 'three';

function workerSource() {
  let setup;

  function shared9e5(r, g, b) {
    const top = Math.max(r, g, b);
    if (top < 1e-7) return 0;
    const exponent = Math.max(-16, Math.floor(Math.log2(top))) + 16;
    let scale = 2 ** (24 - exponent);
    let shift = exponent;
    if (Math.floor(top * scale + 0.5) === 512) {
      scale /= 2;
      shift += 1;
    }
    return ((shift << 27) | (Math.floor(b * scale + 0.5) << 18) | (Math.floor(g * scale + 0.5) << 9) | Math.floor(r * scale + 0.5)) >>> 0;
  }

  function addDirect(packedTotal, weights) {
    const { cells, direct, levels, directCount } = setup;
    for (let n = 0; n < directCount; n++) {
      const r = weights[n * 3];
      const g = weights[n * 3 + 1];
      const b = weights[n * 3 + 2];
      if (r + g + b === 0) continue;
      let at = n * cells * 9;
      for (let cell = 0; cell < cells; cell++, at += 9) {
        const level = 2 ** ((levels[n * cells + cell] / 65535) * 32 - 24) / 6502500;
        const red = direct[at + 6] * r * level;
        const green = direct[at + 7] * g * level;
        const blue = direct[at + 8] * b * level;
        for (let face = 0, to = cell * 18; face < 6; face++, to += 3) {
          const power = direct[at + face] * direct[at + face];
          packedTotal[to] += power * red;
          packedTotal[to + 1] += power * green;
          packedTotal[to + 2] += power * blue;
        }
      }
    }
  }

  function combine({ sun: weights, direct }) {
    const { rank, cells, scale, bases, tint } = setup;
    const total = new Float32Array(cells * 18);
    const light = new Float32Array(cells * 6);
    const count = cells * 6;
    const power = weights.reduce((sum, w) => sum + Math.abs(w), 0);
    for (let channel = 0; channel < 3 && power > 0; channel++) {
      light.fill(0);
      for (let k = 0; k < rank; k++) {
        const w = weights[k * 3 + channel];
        const start = k * count;
        for (let i = 0; i < count; i++) light[i] += w * bases[start + i];
      }
      for (let cell = 0; cell < cells; cell++) {
        const s = (scale[cell] * tint[cell * 3 + channel]) / 100;
        for (let face = 0; face < 6; face++) total[cell * 18 + face * 3 + channel] = Math.max(light[cell * 6 + face] * s, 0);
      }
    }
    addDirect(total, direct);
    const packed = new Uint32Array(cells * 6);
    for (let k = 0; k < cells * 6; k++) packed[k] = shared9e5(total[k * 3], total[k * 3 + 1], total[k * 3 + 2]);
    return packed;
  }

  function fill(target, size, volumes, packed) {
    for (const { dims, start, layer } of volumes) {
      const [dx, dy, dz] = dims;
      let cell = start;
      for (let z = 0; z < dz; z++) for (let y = 0; y < dy; y++) {
        const row = ((z + layer) * size[1] + y) * size[0];
        for (let x = 0; x < dx; x++, cell++) {
          const source = setup.index[cell];
          if (source === 0xffffffff) continue;
          for (let face = 0; face < 6; face++) target[row + x + face * dx] = packed[source * 6 + face];
        }
      }
    }
  }

  return {
    init(message) {
      setup = message;
    },
    run(weights) {
      const packed = combine(weights);
      const { inner, outer } = setup.layout;
      const first = new Uint32Array(inner.size[0] * inner.size[1] * inner.size[2]);
      const second = new Uint32Array(outer.size[0] * outer.size[1] * outer.size[2]);
      fill(first, inner.size, inner.volumes, packed);
      fill(second, outer.size, outer.volumes, packed);
      return [first, second];
    },
  };
}

function layoutOf(volumes) {
  let start = 0;
  const placed = volumes.map((volume) => {
    const item = { dims: volume.dims, start, layer: 0 };
    start += volume.dims[0] * volume.dims[1] * volume.dims[2];
    return item;
  });
  const outer = placed.slice(1);
  let layer = 0;
  for (const item of outer) {
    item.layer = layer;
    layer += item.dims[2];
  }
  return {
    placed,
    inner: { size: [placed[0].dims[0] * 6, placed[0].dims[1], placed[0].dims[2]], volumes: [placed[0]] },
    outer: { size: [Math.max(...outer.map((v) => v.dims[0])) * 6, Math.max(...outer.map((v) => v.dims[1])), layer], volumes: outer },
  };
}

function volumeTexture(size) {
  const texture = new THREE.Data3DTexture(new Uint32Array(size[0] * size[1] * size[2]), ...size);
  texture.format = THREE.RGBFormat;
  texture.type = THREE.UnsignedInt5999Type;
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  texture.unpackAlignment = 4;
  texture.needsUpdate = true;
  return texture;
}

export class GlobalIllumination {
  constructor(bytes, meta, uniforms) {
    this.meta = meta;
    this.layout = layoutOf(meta.volumes);
    this.inner = volumeTexture(this.layout.inner.size);
    this.outer = volumeTexture(this.layout.outer.size);
    this.names = new Map([...meta.suns, ...meta.direct].map((name, k) => [name, k]));
    const view = (key, Type) => {
      const [offset, length] = meta.views[key];
      return new Type(bytes.slice(offset, offset + length).buffer);
    };
    this.coefficients = view('coefficients', Float32Array);
    const setup = {
      rank: meta.rank, cells: meta.cells, directCount: meta.direct.length, layout: this.layout, index: view('cells', Uint32Array), scale: view('scale', Float32Array),
      bases: view('bases', Int8Array), tint: view('tint', Uint8Array), direct: view('direct', Uint8Array), levels: view('levels', Uint16Array),
    };
    this.conditionWeights = new Float32Array(this.names.size * 3);
    this.last = new Float32Array((meta.rank + meta.direct.length) * 3).fill(-1);
    this.busy = false;
    this.version = 0;
    this.#start(setup);
    this.#bind(uniforms);
    const suns = meta.suns.filter((n) => !n.endsWith('_90')).map((n) => n.split('_').slice(1).map(Number));
    this.azimuths = [...new Set(suns.map((s) => s[0]))].sort((a, b) => a - b);
    this.elevations = [...new Set(suns.map((s) => s[1]))].sort((a, b) => a - b);
  }

  #start(setup) {
    try {
      const code = `const engine = (${workerSource.toString()})(); onmessage = ({ data }) => { if (data.setup) { engine.init(data.setup); return; } const [a, b] = engine.run(data.weights); postMessage([a, b], [a.buffer, b.buffer]); };`;
      this.worker = new Worker(URL.createObjectURL(new Blob([code], { type: 'text/javascript' })));
      this.worker.postMessage({ setup }, [setup.index.buffer, setup.scale.buffer, setup.bases.buffer, setup.direct.buffer, setup.levels.buffer]);
      this.worker.onmessage = ({ data }) => this.#accept(data);
    } catch {
      this.engine = workerSource();
      this.engine.init(setup);
    }
  }

  #bind(uniforms) {
    const { placed, inner, outer } = this.layout;
    uniforms.uGiInner = { value: this.inner };
    uniforms.uGiOuter = { value: this.outer };
    uniforms.uGiInnerSize = { value: new THREE.Vector3(...inner.size) };
    uniforms.uGiOuterSize = { value: new THREE.Vector3(...outer.size) };
    uniforms.uGiLow = { value: this.meta.volumes.map((v) => new THREE.Vector4(...v.low, v.spacing)) };
    uniforms.uGiDims = { value: placed.map((p) => new THREE.Vector4(...p.dims, p.layer)) };
  }

  #accept([inner, outer]) {
    this.inner.image.data = inner;
    this.outer.image.data = outer;
    this.inner.needsUpdate = true;
    this.outer.needsUpdate = true;
    this.busy = false;
    this.version++;
    this.onUpdate?.();
  }

  clear() {
    this.conditionWeights.fill(0);
  }

  add(name, r, g, b) {
    const k = this.names.get(name);
    if (k === undefined) return;
    this.conditionWeights[k * 3] += r;
    this.conditionWeights[k * 3 + 1] += g;
    this.conditionWeights[k * 3 + 2] += b;
  }

  addSun(direction, r, g, b) {
    const elevation = THREE.MathUtils.radToDeg(Math.asin(THREE.MathUtils.clamp(direction.y, -1, 1)));
    if (elevation <= 0) return;
    const azimuth = (THREE.MathUtils.radToDeg(Math.atan2(-direction.x, direction.z)) + 360) % 360;
    const step = 360 / this.azimuths.length;
    const a = azimuth / step;
    const a0 = Math.floor(a) % this.azimuths.length;
    const a1 = (a0 + 1) % this.azimuths.length;
    const fa = a - Math.floor(a);
    const ladder = [...this.elevations, 90];
    let e1 = ladder.findIndex((e) => e >= elevation);
    if (e1 < 0) e1 = ladder.length - 1;
    const e0 = Math.max(e1 - 1, 0);
    const fe = e1 === e0 ? 1 : (elevation - ladder[e0]) / (ladder[e1] - ladder[e0]);
    const fade = Math.min(elevation / ladder[0], 1);
    const put = (index, e, w) => {
      const name = ladder[e] === 90 ? 'sun_000_90' : `sun_${String(this.azimuths[index]).padStart(3, '0')}_${String(ladder[e]).padStart(2, '0')}`;
      this.add(name, r * w * fade, g * w * fade, b * w * fade);
    };
    for (const [index, wa] of [[a0, 1 - fa], [a1, fa]]) {
      if (e0 !== e1) put(index, e0, wa * (1 - fe));
      put(index, e1, wa * (e0 === e1 ? 1 : fe));
    }
  }

  commit(tolerance = 0.004) {
    if (this.busy) return;
    const { rank, suns, direct } = this.meta;
    const sun = new Float32Array(rank * 3);
    for (let n = 0; n < suns.length; n++) {
      for (let c = 0; c < 3; c++) {
        const w = this.conditionWeights[n * 3 + c];
        if (w === 0) continue;
        for (let k = 0; k < rank; k++) sun[k * 3 + c] += w * this.coefficients[n * rank + k];
      }
    }
    const weights = { sun, direct: this.conditionWeights.slice(suns.length * 3) };
    if (!this.#moved([sun, weights.direct], [0, sun.length], [sun.length, direct.length * 3], tolerance)) return;
    this.last.set(sun);
    this.last.set(weights.direct, sun.length);
    this.busy = true;
    if (this.worker) this.worker.postMessage({ weights });
    else this.#accept(this.engine.run(weights));
  }

  #moved(groups, starts, lengths, tolerance) {
    return groups.some((group, k) => {
      let change = 0;
      let size = 1e-9;
      for (let i = 0; i < lengths[k]; i++) {
        change = Math.max(change, Math.abs(group[i] - this.last[starts[k] + i]));
        size = Math.max(size, Math.abs(group[i]), Math.abs(this.last[starts[k] + i]));
      }
      return change / size > tolerance;
    });
  }
}
