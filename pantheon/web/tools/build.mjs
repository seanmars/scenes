import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname } from 'node:path';
import { gzipSync } from 'node:zlib';
import { bundle } from './bundle.mjs';
import { collectCredits } from './credits.mjs';

const [out = 'dist/pantheon.html', CACHE = 'assets/cache'] = process.argv.slice(2);
const LFS_POINTER = 'version https://git-lfs.github.com/spec/';

async function load(path) {
  const raw = await readFile(path).catch((error) => {
    if (error.code !== 'ENOENT') throw error;
    throw new Error(`missing build asset ${path}: restore it with git, or regenerate it with tools/pack-all.sh`);
  });
  if (raw.subarray(0, LFS_POINTER.length).toString() === LFS_POINTER) throw new Error(`${path} is only a Git LFS pointer: run "git lfs install" and "git lfs pull"`);
  return raw;
}

async function asset(name, path, compress = true) {
  return embed(name, await load(path), compress);
}

function embed(name, raw, compress = true) {
  const bytes = compress ? gzipSync(raw, { level: 9 }) : raw;
  return { size: bytes.length, name, html: `<script type="application/x-asset" data-name="${name}" data-gzip="${compress ? 1 : 0}">${bytes.toString('base64')}</script>` };
}

async function textureAssets(names) {
  const files = names.flatMap((name) => [`${name}_a.avif`, `${name}_s.avif`]);
  return Promise.all(files.map((file) => asset(`texture/${file}`, `${CACHE}/textures/${file}`, false)));
}

const listed = [
  ['materials.json', `${CACHE}/textures/index.json`],
  ['pantheon.bin', `${CACHE}/pantheon.bin`], ['pantheon.json', `${CACHE}/pantheon.json`],
  ['piazza.bin', `${CACHE}/piazza.bin`], ['piazza.json', `${CACHE}/piazza.json`], ['spots.json', 'assets/surroundings/piazza.json'],
  ['landscape.bin', `${CACHE}/landscape.bin`], ['landscape.json', `${CACHE}/landscape.json`], ['terrain.json', 'assets/surroundings/landscape.json'],
  ['antiquity.bin', `${CACHE}/antiquity.bin`], ['antiquity.json', `${CACHE}/antiquity.json`],
  ['light.bin', `${CACHE}/light.bin`], ['light.json', `${CACHE}/light.json`],
  ['collision.bin', `${CACHE}/gi/collision.bin`], ['collision-antiquity.bin', `${CACHE}/gi/collision-antiquity.bin`], ['collision.json', `${CACHE}/gi/collision.json`],
];
const materials = JSON.parse(await load(`${CACHE}/textures/index.json`));
const credits = embed('credits.json', Buffer.from(JSON.stringify(await collectCredits(materials))));
const jobs = [...listed.map(([name, path]) => asset(name, path)), credits, textureAssets(Object.keys(materials))];
const assets = (await Promise.all(jobs)).flat();
const [script, template] = await Promise.all([bundle('src/main.js'), readFile('src/index.html', 'utf8')]);
const html = template.replace('<!--ASSETS-->', () => assets.map((a) => a.html).join('\n')).replace('<!--SCRIPT-->', () => script);
await mkdir(dirname(out), { recursive: true });
await writeFile(out, html);
const textures = assets.filter((a) => a.name.startsWith('texture/')).reduce((sum, a) => sum + a.size, 0);
console.log(`script ${(script.length / 1e3).toFixed(0)} KB, textures ${(textures / 1e6).toFixed(1)} MB, ${assets.filter((a) => !a.name.startsWith('texture/')).map((a) => `${a.name} ${(a.size / 1e6).toFixed(2)}`).join(', ')}`);
console.log(`${out} ${(html.length / 1e6).toFixed(1)} MB`);
