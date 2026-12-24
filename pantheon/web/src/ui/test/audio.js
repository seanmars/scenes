import { createAudio } from '../../audio/index.js';
import { sunAt } from '../astronomy.js';

const SCENES = {
  'piazza, noon, june': { place: 'piazza', position: [0, 1.7, 95], hour: 12, day: 171 },
  'piazza evening swifts': { place: 'piazza', position: [0, 1.7, 60], hour: 19.2, day: 171 },
  'piazza night crickets': { place: 'piazza', position: [10, 1.7, 60], hour: 23, day: 200 },
  'rotunda, noon': { place: 'rotunda', position: [0, 1.7, 0], hour: 12, day: 171 },
  'rotunda walk': { place: 'rotunda', position: [0, 1.7, 0], hour: 12, day: 20, walk: 1.4 },
  'rotunda rain': { place: 'rotunda', position: [4, 1.7, 6], hour: 15, day: 300, weather: 'rain' },
  'piazza rain': { place: 'piazza', position: [10, 1.7, 60], hour: 15, day: 300, weather: 'rain' },
  'piazza storm thunder': { place: 'piazza', position: [10, 1.7, 60], hour: 15, day: 300, weather: 'storm', thunder: 2 },
  'bells': { place: 'piazza', position: [10, 1.7, -40], hour: 9.97, day: 20, playing: true, timeScale: 1 },
};
const SECONDS = 10;
const RATE = 44100;

async function renderScene(scene) {
  const context = new OfflineAudioContext(2, SECONDS * RATE, RATE);
  const app = {
    state: { hour: scene.hour, day: scene.day, weather: scene.weather ?? 'clear', mode: scene.walk ? 'walk' : 'fly', playing: scene.playing ?? false, timeScale: scene.timeScale ?? 1, volume: 1, muted: false },
    get sun() { return sunAt(this.state.day, this.state.hour); },
    camera: { position: [...scene.position], heading: 180, pitch: 0, place: scene.place },
  };
  const audio = createAudio(app, { context });
  const begin = performance.now();
  audio.resume();
  audio.update(0.06);
  const setup = performance.now() - begin;
  const step = 0.0464;
  for (let t = step; t < SECONDS; t += step) {
    context.suspend(t).then(() => {
      if (scene.walk) app.camera.position[0] += scene.walk * step;
      if (scene.playing) app.state.hour += (step * app.state.timeScale) / 60;
      if (scene.thunder && Math.abs(t - scene.thunder) < step / 2) audio.thunder(0.8, 1);
      audio.update(step);
      context.resume();
    });
  }
  return { buffer: await context.startRendering(), setup };
}

function spectrogram(canvas, data, y, height, label) {
  const context = canvas.getContext('2d');
  const size = 1024;
  const columns = canvas.width - 200;
  const image = context.createImageData(columns, height);
  const window = Float32Array.from({ length: size }, (_, k) => 0.5 - 0.5 * Math.cos((2 * Math.PI * k) / size));
  let [sum, peak] = [0, 0];
  for (const value of data) {
    sum += value * value;
    peak = Math.max(peak, Math.abs(value));
  }
  for (let column = 0; column < columns; column += 1) {
    const start = Math.floor((column / columns) * (data.length - size));
    const [re, im] = [new Float32Array(size), new Float32Array(size)];
    for (let k = 0; k < size; k += 1) re[k] = data[start + k] * window[k];
    transform(re, im);
    for (let row = 0; row < height; row += 1) {
      const frequency = 40 * 400 ** (1 - row / height);
      const bin = Math.min(size / 2 - 1, Math.max(1, Math.round((frequency * size) / RATE)));
      const level = Math.max(0, Math.min(1, (20 * Math.log10(Math.hypot(re[bin], im[bin]) / size + 1e-9) + 110) / 80));
      const at = (row * columns + column) * 4;
      image.data.set([level * 255, level ** 2 * 220, level ** 4 * 160, 255], at);
    }
  }
  context.putImageData(image, 200, y);
  context.fillStyle = '#fff';
  context.font = '13px sans-serif';
  const rms = 20 * Math.log10(Math.sqrt(sum / data.length));
  context.fillText(label, 6, y + 20);
  context.fillText(`rms ${rms.toFixed(1)} dB`, 6, y + 38);
  context.fillText(`peak ${(20 * Math.log10(peak)).toFixed(1)} dB`, 6, y + 56);
  console.log(label, 'rms', rms.toFixed(1), 'peak', (20 * Math.log10(peak)).toFixed(1));
}

function transform(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i += 1) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) [re[i], re[j]] = [re[j], re[i]];
  }
  for (let length = 2; length <= n; length <<= 1) {
    const angle = (-2 * Math.PI) / length;
    for (let i = 0; i < n; i += length) {
      for (let k = 0; k < length / 2; k += 1) {
        const [c, s] = [Math.cos(angle * k), Math.sin(angle * k)];
        const [a, b] = [i + k, i + k + length / 2];
        const [x, y] = [re[b] * c - im[b] * s, re[b] * s + im[b] * c];
        re[b] = re[a] - x;
        im[b] = im[a] - y;
        re[a] += x;
        im[a] += y;
      }
    }
  }
}

async function main() {
  const canvas = document.createElement('canvas');
  const names = Object.keys(SCENES);
  canvas.width = 1560;
  canvas.height = names.length * 98;
  document.body.append(canvas);
  for (const [index, name] of names.entries()) {
    const { buffer, setup } = await renderScene(SCENES[name]);
    console.log(name, 'setup', setup.toFixed(0), 'ms');
    spectrogram(canvas, buffer.getChannelData(0), index * 98, 94, name);
  }
  window.__ready = true;
}

main();
