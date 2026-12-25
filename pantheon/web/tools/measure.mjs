import { spawnSync } from 'node:child_process';
import { writeFile } from 'node:fs/promises';

const VIEWS = {
  fountain: [[8.6, 1.3, 98], [-1.5, 12.5, 40], 'clear'],
  rain: [[8.6, 1.3, 98], [-1.5, 12.5, 40], 'rain'],
  portico: [[-13.6, 1.8, 47.2], [4, 7.6, 31], 'clear'],
  interior: [[0, 1.75, 20.5], [0, 13.2, -10], 'clear'],
  altar: [[1.5, 1.7, -11], [0, 2.5, -20], 'clear'],
  tomb: [[-12, 1.75, -3.5], [-19.4, 3.7, -8], 'clear'],
  aerial: [[-56, 60, 92], [0, 13, 10], 'fair'],
};
const [size = '1920x1080', ...qualities] = process.argv.slice(2);
const steps = [];
for (const quality of qualities.length ? qualities : ['high', 'ultra']) {
  for (const [name, [position, target, weather]] of Object.entries(VIEWS)) {
    steps.push({ eval: `app.set('quality','${quality}');director.stage({position:${JSON.stringify(position)},target:${JSON.stringify(target)},fov:60,hour:15,weather:'${weather}',playing:false});0`, wait: 900 });
    for (const playing of [false, true]) {
      if (playing && name !== 'interior' && name !== 'fountain') continue;
      steps.push({ wait: 10, eval: `(() => { app.set('playing', ${playing}); const gl = director.renderer.getContext(); const p = new Uint8Array(4); const sync = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); for (let k = 0; k < 6; k++) director.frame(0.016); sync(); const t = performance.now(); for (let k = 0; k < 40; k++) director.frame(0.016); const cpu = performance.now() - t; sync(); return '${quality} ${name}${playing ? ' time running' : ''}: ' + ((performance.now() - t) / 40).toFixed(1) + ' ms/frame, script ' + (cpu / 40).toFixed(1) + ' ms, ' + Math.round(app.stats.triangles / 1000) + 'k tris, ' + app.stats.drawCalls + ' draws'; })()` });
    }
  }
}
await writeFile('shots/measure.json', JSON.stringify(steps));
const run = spawnSync(process.execPath, ['tools/shot.mjs', 'dist/pantheon.html', '--steps', 'shots/measure.json', '--size', size, '--quiet'], { encoding: 'utf8' });
console.log(run.stdout.split('\n').filter((line) => /ms\/frame|failed|rror/.test(line)).join('\n').replaceAll('[result] ', ''));
