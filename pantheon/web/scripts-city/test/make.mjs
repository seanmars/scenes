import { readFile, writeFile, readdir } from 'node:fs/promises';
import { bundle } from '../../tools/bundle.mjs';

const root = new URL('../../', import.meta.url);
const model = process.argv[2] ?? 'city';
const files = { city: (await readFile(new URL(`assets/city/${model}.glb`, root))).toString('base64') };
for (const folder of ['assets/city/textures/', '../textures/pbr/']) {
  for (const name of await readdir(new URL(folder, root))) {
    const key = name.replace('.jpg', '');
    if (/^(marble_weathered|roof_tile|granite_pink|granite_grey|bronze_patina|paving_portico|cobble_sampietrini)_/.test(key) || folder.startsWith('assets')) {
      files[key] ??= (await readFile(new URL(folder + name, root))).toString('base64');
    }
  }
}
const script = await bundle(new URL('viewer.js', import.meta.url).pathname.slice(1), { minify: false });
await writeFile(new URL(`dist/test/${model}.html`, root), `<!doctype html><meta charset="utf-8"><style>body{margin:0;overflow:hidden}</style><body><script>window.CITY_FILES=${JSON.stringify(files)}</script><script>${script}</script>`);
