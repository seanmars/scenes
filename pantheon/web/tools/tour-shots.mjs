import { writeFile } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';

const SCENES = {
  front: { position: [0, 2.2, 74], target: [0, 13.4, 44], fov: 56 },
  fountain: { position: [8.6, 1.3, 98], target: [-1.5, 12.5, 40], fov: 52 },
  corner: { position: [-29, 1.4, 72], target: [2, 13.2, 32], fov: 56 },
  portico: { position: [-13.6, 1.8, 47.2], target: [4, 7.6, 31], fov: 75 },
  door: { position: [0, 1.75, 41.5], target: [0, 6.4, 27], fov: 60 },
  interior: { position: [0, 1.75, 20.5], target: [0, 13.2, -10], fov: 90, hour: 13 },
  beam: { position: [-14, 1.8, -12], target: [6, 13, 12], fov: 85, hour: 12.4 },
  up: { position: [0, 1.6, 0.6], target: [0, 43, -0.6], fov: 88, hour: 12 },
  apse: { position: [0, 1.7, 2.5], target: [0, 8.6, -22], fov: 62, hour: 12 },
  aedicule: { position: [9.4, 2, 3.2], target: [20, 5.2, 8.3], fov: 50, hour: 14 },
  coffers: { position: [-8, 22.5, 7], target: [15, 33.5, -10], fov: 54, hour: 11 },
  rim: { position: [6.4, 47.2, 7.2], target: [-1.6, 40.5, -1.8], fov: 62 },
  aerial: { position: [-56, 60, 92], target: [0, 13, 10], fov: 44 },
  cut: { position: [78, 24, 14], target: [0, 18, 9], fov: 48, 'section.on': true, 'section.axis': 'x', 'section.offset': 0 },
  court: { position: [0, 2.6, 128], target: [0, 11, 40], fov: 50 },
  courtair: { position: [-70, 58, 165], target: [0, 8, 60], fov: 52 },
  rear: { position: [31, 1.4, -39.5], target: [3, 15.5, -14], fov: 68 },
};

const [prefix, ...requests] = process.argv.slice(2);
const steps = requests.map((request) => {
  const [name, ...pairs] = request.split(',');
  const values = Object.fromEntries(pairs.map((pair) => {
    const at = pair.indexOf('=');
    const text = pair.slice(at + 1);
    return [pair.slice(0, at), /^-?[\d.]+$/.test(text) ? Number(text) : text === 'true' ? true : text === 'false' ? false : text];
  }));
  const { as, wait = 1600, ui = false, ...rest } = values;
  const stage = { 'section.on': false, weather: 'clear', era: 'today', hour: 17.6, day: 172, ...SCENES[name], ...rest };
  return { eval: `document.getElementById('interface').style.display=${ui ? "'block'" : "'none'"};director.stage(${JSON.stringify(stage)});0`, wait, out: `shots/${prefix}_${as ?? name}.png` };
});
steps.push({ eval: 'JSON.stringify({fps:Math.round(app.stats.fps),tri:app.stats.triangles,draws:app.stats.drawCalls,size:[director.pipeline.width,director.pipeline.height],exposure:0})', wait: 10 });
await writeFile(`shots/${prefix}_steps.json`, JSON.stringify(steps));
const result = spawnSync(process.execPath, ['tools/shot.mjs', 'dist/pantheon.html', '--steps', `shots/${prefix}_steps.json`], { encoding: 'utf8' });
console.log(result.stdout.split('\n').filter((line) => !/Program Info Log|warning X|^\(|^\[result\] 0/.test(line)).join('\n').slice(0, 1800), result.stderr.slice(0, 1000));

const shown = steps.filter((step) => step.out).map((step) => step.out);
if (shown.length > 1) {
  const columns = shown.length > 4 ? 3 : 2;
  const layout = shown.map((_, k) => `${k % columns ? Array(k % columns).fill('w0').join('+') : 0}_${Math.floor(k / columns) ? Array(Math.floor(k / columns)).fill('h0').join('+') : 0}`).join('|');
  spawnSync('ffmpeg', ['-v', 'error', '-y', ...shown.flatMap((f) => ['-i', f]), '-filter_complex', `${shown.map((_, k) => `[${k}]`).join('')}xstack=inputs=${shown.length}:layout=${layout}:fill=black,scale=2000:-1`, `shots/${prefix}_sheet.png`]);
}
