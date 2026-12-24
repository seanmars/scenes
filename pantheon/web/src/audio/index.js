import { cricketNoise, impulseResponse, pinkNoise, rainNoise, waterNoise } from './synth.js';
import { playBell, playDrip, playStep, playSwift, playThunder } from './voices.js';

const CONTROL_INTERVAL = 0.05;
const FOUNTAIN = [0, 1, 80];
const AXIS_OFFSET = 5.5;
const STRIDE = 0.74;
const MAX_STEP_JUMP = 1.2;
const INSIDENESS = { rotunda: 1, exedra: 1, passage: 0.7, portico: 0.22, piazza: 0, roof: 0, air: 0 };
const HARD_FLOORS = new Set(['rotunda', 'exedra', 'passage', 'portico']);
const WIND = { clear: 0.16, fair: 0.24, overcast: 0.34, rain: 0.42, storm: 0.95, fog: 0.08, snow: 0.3 };
const RAIN = { rain: 0.75, storm: 1 };
const CALM_SKIES = new Set(['clear', 'fair', 'overcast']);

const smoothstep = (low, high, value) => {
  const t = Math.min(1, Math.max(0, (value - low) / (high - low)));
  return t * t * (3 - 2 * t);
};
const asArray = (point) => (Array.isArray(point) ? point : [point.x, point.y, point.z]);

function createLoop(context, buffer, output, filters = []) {
  const source = new AudioBufferSourceNode(context, { buffer, loop: true });
  const gain = new GainNode(context, { gain: 0 });
  [source, ...filters, gain, output].reduce((from, to) => from.connect(to));
  source.start(0, Math.random() * buffer.duration);
  return { gain, level: 0 };
}

function setLevel(context, layer, value, time = 0.5) {
  if (Math.abs(layer.level - value) < 0.002 && value !== 0) return;
  if (layer.level === value) return;
  layer.level = value;
  layer.gain.gain.setTargetAtTime(value, context.currentTime, time);
}

function buildGraph(context) {
  const master = new GainNode(context, { gain: 0 });
  const limiter = new DynamicsCompressorNode(context, { threshold: -14, knee: 12, ratio: 5, attack: 0.004, release: 0.25 });
  master.connect(limiter).connect(context.destination);

  const rotunda = new ConvolverNode(context, { buffer: impulseResponse(context, { seconds: 7, brightness: 0.34, predelay: 0.03, echoes: [[0.052, 0.4], [0.091, 0.28], [0.126, 0.45], [0.19, 0.2], [0.252, 0.22]] }) });
  const portico = new ConvolverNode(context, { buffer: impulseResponse(context, { seconds: 1.5, brightness: 0.5, predelay: 0.012, echoes: [[0.024, 0.5], [0.047, 0.3]] }) });
  const rotundaSend = new GainNode(context, { gain: 0 });
  const porticoSend = new GainNode(context, { gain: 0 });
  rotundaSend.connect(rotunda).connect(new GainNode(context, { gain: 0.9 })).connect(master);
  porticoSend.connect(portico).connect(new GainNode(context, { gain: 0.7 })).connect(master);

  const muffle = new BiquadFilterNode(context, { type: 'lowpass', frequency: 18000, Q: 0.3 });
  const outdoors = new GainNode(context, { gain: 1 });
  outdoors.connect(muffle).connect(master);
  muffle.connect(new GainNode(context, { gain: 0.16 })).connect(rotundaSend);
  const nearby = new GainNode(context, { gain: 1 });
  nearby.connect(master);
  nearby.connect(rotundaSend);
  nearby.connect(porticoSend);
  return { master, outdoors, muffle, nearby, rotundaSend, porticoSend };
}

function buildLayers(context, graph, pink) {
  const fountainPlace = new PannerNode(context, { panningModel: 'equalpower', distanceModel: 'inverse', refDistance: 5, rolloffFactor: 1.35, positionX: FOUNTAIN[0], positionY: FOUNTAIN[1], positionZ: FOUNTAIN[2] });
  const oculusPlace = new PannerNode(context, { panningModel: 'equalpower', distanceModel: 'inverse', refDistance: 7, rolloffFactor: 0.8, positionX: 0, positionY: 0, positionZ: 0 });
  fountainPlace.connect(graph.outdoors);
  oculusPlace.connect(graph.nearby);
  const howl = new BiquadFilterNode(context, { type: 'bandpass', frequency: 420, Q: 1.6 });
  return {
    howl,
    wind: createLoop(context, pink, graph.outdoors, [new BiquadFilterNode(context, { type: 'lowpass', frequency: 520, Q: 0.4 })]),
    gust: createLoop(context, pink, graph.outdoors, [howl]),
    room: createLoop(context, pink, graph.master, [new BiquadFilterNode(context, { type: 'lowpass', frequency: 130, Q: 0.5 })]),
    fountain: createLoop(context, waterNoise(context), fountainPlace),
    makeRain: () => ({
      rain: createLoop(context, rainNoise(context, { density: 1500, hiss: 0.09 }), graph.outdoors, [new BiquadFilterNode(context, { type: 'highpass', frequency: 260 })]),
      shaft: createLoop(context, rainNoise(context, { density: 190, hiss: 0.014 }), oculusPlace),
    }),
    makeCrickets: () => createLoop(context, cricketNoise(context), graph.outdoors),
  };
}

export function createAudio(app, options = {}) {
  let context = null;
  let graph = null;
  let layers = null;
  let pink = null;
  let volume = null;
  let shownVolume = -1;
  let clockTime = 0;
  let controlTime = CONTROL_INTERVAL;
  let inside = 0;
  let nextSwift = 0;
  let nextDrip = 0;
  let lastHour = app.state.hour;
  let lastPosition = null;
  let walked = 0;

  function start() {
    context = options.context ?? new AudioContext({ latencyHint: 'balanced' });
    graph = buildGraph(context);
    pink = pinkNoise(context);
    layers = buildLayers(context, graph, pink);
  }

  function applyVolume() {
    const value = app.state.muted ? 0 : (volume ?? app.state.volume);
    if (value === shownVolume) return;
    shownVolume = value;
    graph.master.gain.setTargetAtTime(value ** 1.6, context.currentTime, 0.12);
  }

  function moveListener({ position, heading, pitch }) {
    const [x, y, z] = asArray(position);
    const { listener } = context;
    const [h, p] = [((heading + AXIS_OFFSET) * Math.PI) / 180, (pitch * Math.PI) / 180];
    const now = context.currentTime;
    const values = [['positionX', x], ['positionY', y], ['positionZ', z], ['forwardX', -Math.sin(h) * Math.cos(p)], ['forwardY', Math.sin(p)], ['forwardZ', Math.cos(h) * Math.cos(p)]];
    for (const [name, value] of values) listener[name].setTargetAtTime(value, now, 0.05);
  }

  function mixPlace(dt, info) {
    inside += ((INSIDENESS[info.place] ?? 0) - inside) * (1 - Math.exp(-dt / 0.35));
    const now = context.currentTime;
    graph.muffle.frequency.setTargetAtTime(18000 * (0.045 ** inside), now, 0.15);
    graph.outdoors.gain.setTargetAtTime(1 - inside * 0.8, now, 0.15);
    graph.rotundaSend.gain.setTargetAtTime(smoothstep(0.4, 1, inside) * 0.55, now, 0.2);
    graph.porticoSend.gain.setTargetAtTime(info.place === 'portico' || info.place === 'passage' ? 0.5 : 0, now, 0.3);
  }

  function mixWeather(height) {
    const { weather, day } = app.state;
    const wind = WIND[weather] ?? 0.2;
    const breath = 0.62 + 0.38 * Math.sin(clockTime * 0.31) * Math.sin(clockTime * 0.127 + 1.3);
    const lift = 1 + smoothstep(8, 70, height) * 1.3;
    setLevel(context, layers.wind, wind * breath * lift * 0.55, 0.8);
    setLevel(context, layers.gust, wind * wind * lift * Math.max(0, Math.sin(clockTime * 0.23 + Math.sin(clockTime * 0.081) * 2)) * 0.5, 0.7);
    layers.howl.frequency.setTargetAtTime(330 + 260 * breath, context.currentTime, 0.9);
    setLevel(context, layers.room, inside * 0.03, 0.8);
    setLevel(context, layers.fountain, 0.95, 0.5);

    const rain = RAIN[weather] ?? 0;
    if (rain && !layers.rain) Object.assign(layers, layers.makeRain());
    if (layers.rain) {
      setLevel(context, layers.rain, rain * (1 - smoothstep(40, 110, height) * 0.7) * 0.34, 1.4);
      setLevel(context, layers.shaft, rain * smoothstep(0.5, 1, inside) * 0.6, 1.4);
    }
    const night = 1 - smoothstep(-9, -3, app.sun.elevation);
    const warm = smoothstep(125, 160, day) * (1 - smoothstep(265, 295, day));
    const singing = CALM_SKIES.has(weather) ? night * warm * (1 - smoothstep(12, 45, height)) : 0;
    if (singing > 0 && !layers.crickets) layers.crickets = layers.makeCrickets();
    if (layers.crickets) setLevel(context, layers.crickets, singing * 0.8, 2.5);
  }

  function maybeSwift(height) {
    const { weather, day } = app.state;
    const { elevation } = app.sun;
    const season = day > 95 && day < 225;
    if (!season || !CALM_SKIES.has(weather) || elevation < -3 || clockTime < nextSwift) return;
    const evening = 1 - smoothstep(14, 38, elevation);
    nextSwift = clockTime + (0.5 + Math.random() * 5) / (0.45 + evening * 1.6);
    const calls = evening > 0.5 && Math.random() < 0.55 ? 2 + Math.floor(Math.random() * 3) : 1;
    const loudness = (0.035 + 0.055 * evening) * (0.6 + smoothstep(10, 45, height) * 0.7);
    for (let k = 0; k < calls; k += 1) playSwift(context, graph.outdoors, { start: context.currentTime + 0.02 + k * (0.1 + Math.random() * 0.22), gain: loudness * (0.4 + Math.random() * 0.6) });
  }

  function maybeDrip() {
    if (!RAIN[app.state.weather] || inside < 0.6 || clockTime < nextDrip) return;
    nextDrip = clockTime + 0.25 + Math.random() * 1.6;
    playDrip(context, graph.nearby, { start: context.currentTime + 0.01, gain: 0.03 + Math.random() * 0.05 });
  }

  function ringHour() {
    const { hour, playing, timeScale } = app.state;
    const step = (hour - lastHour + 24) % 24;
    const crossed = Math.floor(hour) !== Math.floor(lastHour);
    lastHour = hour;
    if (!playing || !crossed || step > 0.25 || hour < 6.9 || hour >= 21.5) return;
    const count = Math.floor(hour) % 12 || 12;
    const strikes = timeScale > 0.6 ? Math.min(count, 3) : count;
    for (let k = 0; k < strikes; k += 1) playBell(context, graph.outdoors, { start: context.currentTime + 0.05 + k * 2.3, pitch: 311, gain: 0.075 });
    playBell(context, graph.outdoors, { start: context.currentTime + 1.4, pitch: 233, gain: 0.03 });
  }

  function walk(info) {
    const position = asArray(info.position);
    const previous = lastPosition;
    lastPosition = position.slice();
    if (!previous || app.state.mode !== 'walk') return;
    const travelled = Math.hypot(position[0] - previous[0], position[2] - previous[2]);
    if (travelled > MAX_STEP_JUMP) {
      walked = 0;
      return;
    }
    walked += travelled;
    if (walked < STRIDE) return;
    walked = 0;
    playStep(context, pink, graph.nearby, { start: context.currentTime + 0.005, hard: HARD_FLOORS.has(info.place), gain: 0.5 });
  }

  return {
    resume() {
      if (!context) start();
      return options.context ? Promise.resolve() : context.resume();
    },
    update(dt, listenerInfo) {
      if (!context || (context.state !== 'running' && !options.context)) return;
      const info = { position: app.camera.position, heading: app.camera.heading, pitch: app.camera.pitch, place: app.camera.place, ...listenerInfo };
      clockTime += dt;
      controlTime += dt;
      walk(info);
      if (controlTime < CONTROL_INTERVAL) return;
      const elapsed = controlTime;
      controlTime = 0;
      const height = asArray(info.position)[1];
      applyVolume();
      moveListener(info);
      mixPlace(elapsed, info);
      mixWeather(height);
      maybeSwift(height);
      maybeDrip();
      ringHour();
    },
    setVolume(value) {
      volume = value;
      if (context) applyVolume();
    },
    thunder(delay, strength) {
      if (!context || shownVolume <= 0) return;
      playThunder(context, pink, graph.outdoors, { start: context.currentTime + Math.max(0, delay), strength: Math.min(1.2, strength), distance: Math.max(0, delay) });
      if (inside > 0.5) playThunder(context, pink, graph.nearby, { start: context.currentTime + Math.max(0, delay) + 0.08, strength: strength * 0.25, distance: delay + 5 });
    },
  };
}
