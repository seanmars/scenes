import * as THREE from 'three';

async function decode(bytes, scale) {
  const options = { colorSpaceConversion: 'none', premultiplyAlpha: 'none' };
  const bitmap = await createImageBitmap(new Blob([bytes], { type: 'image/avif' }), options);
  if (scale === 1) return bitmap;
  const small = await createImageBitmap(bitmap, { ...options, resizeWidth: Math.round(bitmap.width * scale), resizeHeight: Math.round(bitmap.height * scale), resizeQuality: 'medium' });
  bitmap.close();
  return small;
}

function toTexture(bitmap, renderer, srgb) {
  const texture = new THREE.Texture(bitmap);
  texture.flipY = false;
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.anisotropy = Math.min(12, renderer.capabilities.getMaxAnisotropy());
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  texture.needsUpdate = true;
  texture.onUpdate = () => {
    bitmap.close();
    texture.onUpdate = null;
  };
  return texture;
}

export async function loadTextures(archive, library, renderer, scale, report) {
  const names = archive.names('texture/').filter((n) => n.endsWith('_a.avif')).map((n) => n.slice(8, -7));
  let done = 0;
  const queue = [...names];
  const lane = async () => {
    while (queue.length) {
      const name = queue.shift();
      const [albedo, surface] = await Promise.all(['a', 's'].map(async (kind) => decode(await archive.bytes(`texture/${name}_${kind}.avif`), scale)));
      library.setTextures(name, toTexture(albedo, renderer, true), toTexture(surface, renderer, false));
      report(++done / names.length);
    }
  };
  await Promise.all(Array.from({ length: 6 }, lane));
}

function tileableNoise(size, octaves, seed) {
  const result = new Float32Array(size * size);
  let state = seed;
  const random = () => ((state = (state * 16807) % 2147483647) / 2147483647);
  const smooth = (t) => t * t * (3 - 2 * t);
  for (const [cells, weight] of octaves) {
    const grid = Float32Array.from({ length: cells * cells }, random);
    const step = Array.from({ length: size }, (_, x) => {
      const u = (x / size) * cells;
      const low = Math.floor(u);
      return [low, (low + 1) % cells, smooth(u - low)];
    });
    for (let y = 0, at = 0; y < size; y++) {
      const [j0, j1, g] = step[y];
      for (let x = 0; x < size; x++, at++) {
        const [i0, i1, f] = step[x];
        result[at] += weight * ((grid[i0 + j0 * cells] * (1 - f) + grid[i1 + j0 * cells] * f) * (1 - g) + (grid[i0 + j1 * cells] * (1 - f) + grid[i1 + j1 * cells] * f) * g);
      }
    }
  }
  return result;
}

export function detailTexture(size = 512) {
  const height = tileableNoise(size, [[32, 0.2], [64, 0.3], [128, 0.3], [256, 0.2]], 41);
  const cloud = tileableNoise(size, [[8, 0.5], [16, 0.27], [32, 0.14], [64, 0.09]], 77);
  const data = new Uint8Array(size * size * 4);
  const mask = size - 1;
  const h = (x, y) => height[(y & mask) * size + (x & mask)];
  const byte = (v) => Math.min(Math.max(v, 0), 255);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const at = (y * size + x) * 4;
    data[at] = byte(128 + (h(x - 1, y) - h(x + 1, y)) * 420);
    data[at + 1] = byte(128 + (h(x, y - 1) - h(x, y + 1)) * 420);
    data[at + 2] = byte((h(x, y) - 0.5) * 420 + 128);
    data[at + 3] = byte((cloud[y * size + x] - 0.5) * 330 + 128);
  }
  const texture = new THREE.DataTexture(data, size, size);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.magFilter = THREE.LinearFilter;
  texture.generateMipmaps = true;
  texture.anisotropy = 8;
  texture.needsUpdate = true;
  return texture;
}

export function renderTopMap(renderer, scene, model, bounds, absentZones) {
  const target = new THREE.WebGLRenderTarget(1024, Math.round((1024 * bounds.w) / bounds.z), { format: THREE.RedFormat, type: THREE.FloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  const inside = ({ center, radius }) => center.x + radius > bounds.x && center.x - radius < bounds.x + bounds.z && center.z + radius > bounds.y && center.z - radius < bounds.y + bounds.w;
  model.select({ pass: 'top', forceLevel: 1, accepts: (sphere, zone) => zone !== 'grass' && !absentZones.includes(zone) && inside(sphere) });
  renderer.setRenderTarget(target);
  renderer.setClearColor(0x000000, 1);
  renderer.clear(true, true, false);
  renderer.render(scene, new THREE.Camera());
  renderer.setRenderTarget(null);
  return target.texture;
}
