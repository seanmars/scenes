import { createRandom } from './synth.js';

const random = createRandom(7);
const between = (low, high) => low + random() * (high - low);

function envelope(param, start, points) {
  param.setValueAtTime(0.0001, start);
  for (const [time, value] of points) param.exponentialRampToValueAtTime(Math.max(0.0001, value), start + time);
}

function noiseSource(context, buffer, start, duration) {
  const source = context.createBufferSource();
  source.buffer = buffer;
  source.loop = true;
  source.start(start, random() * (buffer.duration - 0.1));
  source.stop(start + duration);
  return source;
}

function filter(context, type, frequency, q = 0.7) {
  return new BiquadFilterNode(context, { type, frequency, Q: q });
}

function chain(...nodes) {
  nodes.reduce((from, to) => from.connect(to));
  return nodes.at(-1);
}

export function playThunder(context, noise, output, { start, strength, distance }) {
  const near = Math.min(1, Math.max(0, 1 - distance / 9));
  const duration = 5 + distance * 0.55 + random() * 2;
  const rumble = noiseSource(context, noise, start, duration);
  const body = filter(context, 'lowpass', 220, 0.5);
  body.frequency.setValueAtTime(260 + near * 900, start);
  body.frequency.exponentialRampToValueAtTime(62, start + duration * 0.8);
  const swell = new GainNode(context, { gain: 0 });
  const rolls = [[0.06 + distance * 0.05, 0.7]];
  for (let time = 0.5; time < duration * 0.75; time += between(0.35, 0.95)) {
    const level = Math.exp((-2.6 * time) / duration) * between(0.35, 1);
    rolls.push([time, level * 0.35], [time + 0.12, level]);
  }
  envelope(swell.gain, start, [...rolls, [duration, 0.0001]]);
  chain(rumble, body, swell, new GainNode(context, { gain: 4.2 * strength }), output);
  if (near < 0.25) return;
  const crack = noiseSource(context, noise, start, 0.9);
  const edge = new GainNode(context, { gain: 0 });
  envelope(edge.gain, start, [[0.004, near], [0.05, near * 0.25], [0.09, near * 0.8], [0.2, near * 0.16], [0.27, near * 0.4], [0.85, 0.0001]]);
  chain(crack, filter(context, 'bandpass', 1500, 0.4), edge, new GainNode(context, { gain: 2 * strength }), output);
}

const BELL_PARTIALS = [[0.5, 0.5, 5.2], [1, 0.7, 3.8], [1.19, 0.42, 3], [1.5, 0.24, 2.2], [2, 0.6, 1.9], [2.51, 0.18, 1.2], [3.01, 0.14, 0.9], [4.1, 0.07, 0.6]];

export function playBell(context, output, { start, pitch, gain }) {
  const strike = new GainNode(context, { gain });
  chain(strike, filter(context, 'lowpass', 1700, 0.3), output);
  for (const [ratio, level, decay] of BELL_PARTIALS) {
    const tone = new OscillatorNode(context, { frequency: pitch * ratio * (1 + (random() - 0.5) * 0.002) });
    const fade = new GainNode(context, { gain: 0 });
    envelope(fade.gain, start, [[0.008, level], [decay, 0.0001]]);
    chain(tone, fade, strike);
    tone.start(start);
    tone.stop(start + decay + 0.1);
  }
}

export function playSwift(context, output, { start, gain }) {
  const duration = between(0.5, 1.25);
  const top = between(5600, 6900);
  const pan = new StereoPannerNode(context, { pan: between(-0.9, 0.9) });
  const side = pan.pan.value;
  pan.pan.setValueAtTime(side, start);
  pan.pan.linearRampToValueAtTime(-side * between(0.2, 0.9), start + duration);
  const voice = new OscillatorNode(context, { type: 'triangle', frequency: top });
  voice.frequency.setValueAtTime(top * 0.93, start);
  voice.frequency.linearRampToValueAtTime(top, start + duration * 0.25);
  voice.frequency.linearRampToValueAtTime(top * between(0.78, 0.86), start + duration);
  const trill = new OscillatorNode(context, { type: 'sine', frequency: between(74, 96) });
  const depth = new GainNode(context, { gain: 0.5 });
  const shimmer = new GainNode(context, { gain: 0.5 });
  const wobble = new GainNode(context, { gain: 240 });
  const loudness = new GainNode(context, { gain: 0 });
  envelope(loudness.gain, start, [[duration * 0.3, gain], [duration * 0.7, gain * 0.7], [duration, 0.0001]]);
  trill.connect(depth).connect(shimmer.gain);
  trill.connect(wobble).connect(voice.frequency);
  chain(voice, shimmer, filter(context, 'bandpass', 5600, 0.8), loudness, pan, output);
  for (const node of [voice, trill]) {
    node.start(start);
    node.stop(start + duration + 0.05);
  }
}

export function playStep(context, noise, output, { start, hard, gain }) {
  const weight = between(0.75, 1.1) * gain;
  const heel = noiseSource(context, noise, start, 0.09);
  const click = new GainNode(context, { gain: 0 });
  envelope(click.gain, start, [[0.002, weight * (hard ? 1.1 : 0.5)], [hard ? 0.028 : 0.05, 0.0001]]);
  chain(heel, filter(context, 'bandpass', hard ? between(1500, 2300) : between(700, 1100), 1.1), click, output);
  const thump = new OscillatorNode(context, { frequency: 120 });
  thump.frequency.setValueAtTime(between(115, 140), start);
  thump.frequency.exponentialRampToValueAtTime(58, start + 0.07);
  const body = new GainNode(context, { gain: 0 });
  envelope(body.gain, start, [[0.004, weight * 0.34], [0.085, 0.0001]]);
  chain(thump, body, output);
  thump.start(start);
  thump.stop(start + 0.1);
  const sole = noiseSource(context, noise, start + 0.07, 0.12);
  const scuff = new GainNode(context, { gain: 0 });
  envelope(scuff.gain, start + 0.07, [[0.02, weight * 0.2], [0.11, 0.0001]]);
  chain(sole, filter(context, 'bandpass', hard ? 3200 : 1900, 0.8), scuff, output);
}

export function playDrip(context, output, { start, gain }) {
  const pitch = between(900, 1900);
  const tone = new OscillatorNode(context, { frequency: pitch });
  tone.frequency.setValueAtTime(pitch, start);
  tone.frequency.exponentialRampToValueAtTime(pitch * between(1.3, 1.7), start + 0.05);
  const fade = new GainNode(context, { gain: 0 });
  envelope(fade.gain, start, [[0.002, gain], [0.07, 0.0001]]);
  chain(tone, fade, new StereoPannerNode(context, { pan: between(-0.6, 0.6) }), output);
  tone.start(start);
  tone.stop(start + 0.09);
}
