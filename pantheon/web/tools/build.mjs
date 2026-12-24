import { readFile, writeFile, readdir, stat, mkdir } from 'node:fs/promises';
import { dirname } from 'node:path';
import { gzipSync } from 'node:zlib';
import { bundle } from './bundle.mjs';

const CACHE = 'assets/cache';
const [out = 'dist/pantheon.html'] = process.argv.slice(2);
const exists = (path) => stat(path).then(() => true, () => false);

async function asset(name, path, compress = true) {
  const raw = await readFile(path);
  const bytes = compress ? gzipSync(raw, { level: 9 }) : raw;
  return { size: bytes.length, name, html: `<script type="application/x-asset" data-name="${name}" data-gzip="${compress ? 1 : 0}">${bytes.toString('base64')}</script>` };
}

const listed = [
  ['pantheon.bin', `${CACHE}/pantheon.bin`], ['pantheon.json', `${CACHE}/pantheon.json`],
  ['city.bin', `${CACHE}/city.bin`], ['city.json', `${CACHE}/city.json`], ['spots.json', 'assets/city/city.json'],
  ['antiquity.bin', `${CACHE}/antiquity.bin`], ['antiquity.json', `${CACHE}/antiquity.json`],
  ['light.bin', `${CACHE}/light.bin`], ['light.json', `${CACHE}/light.json`],
  ['collision.bin', `${CACHE}/gi/collision.bin`], ['collision-antiquity.bin', `${CACHE}/gi/collision-antiquity.bin`], ['collision.json', `${CACHE}/gi/collision.json`],
];
const jobs = [];
for (const [name, path] of listed) if (await exists(path)) jobs.push(asset(name, path));
for (const folder of ['textures', 'textures-city']) {
  if (!(await exists(`${CACHE}/${folder}`))) continue;
  for (const file of await readdir(`${CACHE}/${folder}`)) if (file.endsWith('.avif')) jobs.push(asset(`texture/${file}`, `${CACHE}/${folder}/${file}`, false));
}
const [script, template, assets] = await Promise.all([bundle('src/main.js'), readFile('src/index.html', 'utf8'), Promise.all(jobs)]);
const html = template.replace('<!--ASSETS-->', () => assets.map((a) => a.html).join('\n')).replace('<!--SCRIPT-->', () => script);
await mkdir(dirname(out), { recursive: true });
await writeFile(out, html);
const textures = assets.filter((a) => a.name.startsWith('texture/')).reduce((sum, a) => sum + a.size, 0);
console.log(`script ${(script.length / 1e3).toFixed(0)} KB, textures ${(textures / 1e6).toFixed(1)} MB, ${assets.filter((a) => !a.name.startsWith('texture/')).map((a) => `${a.name} ${(a.size / 1e6).toFixed(2)}`).join(', ')}`);
console.log(`${out} ${(html.length / 1e6).toFixed(1)} MB`);
