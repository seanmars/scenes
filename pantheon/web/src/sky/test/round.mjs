import { spawnSync } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';

const [name, cols, width, ...specs] = process.argv.slice(2);
mkdirSync('dist/test/sky', { recursive: true });
const base = { azimuth: 250, pitch: 16, fov: 65, position: [0, 62, 70], override: {}, exposure: 0, freeze: false, day: 172, moonAzimuth: 150, moonElevation: 35, moonPhase: 0.97 };
const steps = specs.map((spec, i) => {
  const { wait = 2200, run = '', ...values } = (0, eval)(`(${spec})`);
  return { eval: `window.t.set(${JSON.stringify({ ...base, ...values })});${run};undefined`, wait, out: `dist/test/sky/${name}_${i}.png` };
});
steps.push({ eval: 'window.t.gpu()', wait: 0 });
writeFileSync(`dist/test/sky/${name}.json`, JSON.stringify(steps));
const run = (command, args) => process.stdout.write(spawnSync(command, args, { encoding: 'utf8', shell: false }).stdout ?? '');
run('node', ['tools/page.mjs', `src/sky/test/${process.env.ENTRY ?? 'sky'}.js`, 'dist/test/sky.html']);
run('node', ['tools/shot.mjs', 'dist/test/sky.html', '--steps', `dist/test/sky/${name}.json`, '--size', process.env.SIZE ?? '1600x900']);
run('uv', ['run', '--with', 'pillow', 'python', 'src/sky/test/montage.py', `shots/sky_${name}.png`, cols, width, ...specs.map((_, i) => `dist/test/sky/${name}_${i}.png`)]);
