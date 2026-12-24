const TAU = Math.PI * 2;

export function createRandom(seed) {
  let state = seed;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function createBuffer(context, seconds, fill, channels = 2) {
  const length = Math.floor(seconds * context.sampleRate);
  const buffer = context.createBuffer(channels, length, context.sampleRate);
  for (let channel = 0; channel < channels; channel += 1) fill(buffer.getChannelData(channel), channel, context.sampleRate);
  return buffer;
}

function closeLoop(data, overlap) {
  const start = data.length - overlap;
  for (let k = 0; k < overlap; k += 1) {
    const t = k / overlap;
    data[start + k] = data[start + k] * Math.sqrt(1 - t) + data[k] * Math.sqrt(t);
  }
  data.copyWithin(0, overlap);
}

function loopBuffer(context, seconds, fill) {
  const overlap = Math.floor(context.sampleRate * 0.5);
  const long = createBuffer(context, seconds + 0.5, (data, channel, rate) => {
    fill(data, channel, rate);
    closeLoop(data, overlap);
  });
  const loop = context.createBuffer(2, long.length - overlap, context.sampleRate);
  for (let channel = 0; channel < 2; channel += 1) loop.copyToChannel(long.getChannelData(channel).subarray(0, loop.length), channel);
  return loop;
}

export function pinkNoise(context, seconds = 9) {
  return loopBuffer(context, seconds, (data, channel) => {
    const random = createRandom(11 + channel);
    const poles = [0.99765, 0.963, 0.57];
    const gains = [0.099046, 0.2965164, 1.0526913];
    const memory = [0, 0, 0];
    for (let k = 0; k < data.length; k += 1) {
      const white = random() * 2 - 1;
      let sum = white * 0.1848;
      for (let p = 0; p < 3; p += 1) {
        memory[p] = poles[p] * memory[p] + white * gains[p];
        sum += memory[p];
      }
      data[k] = sum * 0.16;
    }
  });
}

function createGrains(rate, random, count = 220) {
  return Array.from({ length: count }, () => {
    const frequency = 1000 * 6.5 ** random();
    const decay = 0.0009 + random() * 0.0034;
    const grain = new Float32Array(Math.floor(decay * 4.5 * rate));
    for (let k = 0; k < grain.length; k += 1) grain[k] = Math.sin((TAU * frequency * k) / rate) * Math.exp(-k / (decay * rate));
    return grain;
  });
}

function scatterGrains(data, grains, random, count) {
  for (let drop = 0; drop < count; drop += 1) {
    const grain = grains[Math.floor(random() * grains.length)];
    const start = Math.floor(random() * (data.length - grain.length));
    const amplitude = 0.07 + 0.5 * random() ** 5;
    for (let k = 0; k < grain.length; k += 1) data[start + k] += grain[k] * amplitude;
  }
}

export function rainNoise(context, { density, hiss, seconds = 6 }) {
  const grains = createGrains(context.sampleRate, createRandom(31));
  return loopBuffer(context, seconds, (data, channel) => {
    const random = createRandom(29 + channel);
    let low = 0;
    for (let k = 0; k < data.length; k += 1) {
      const white = random() * 2 - 1;
      low += (white - low) * 0.32;
      data[k] = (white - low) * hiss;
    }
    scatterGrains(data, grains, random, density * seconds);
  });
}

export function waterNoise(context, seconds = 8) {
  return loopBuffer(context, seconds, (data, channel, rate) => {
    const random = createRandom(53 + channel);
    let [low, slow] = [0, 0];
    for (let k = 0; k < data.length; k += 1) {
      const white = random() * 2 - 1;
      low += (white - low) * 0.18;
      slow += (low - slow) * 0.02;
      data[k] = (low - slow) * 0.34;
    }
    for (let bubble = 0; bubble < seconds * 46; bubble += 1) {
      const start = Math.floor(random() * data.length);
      const frequency = 320 + random() * 1100;
      const duration = 0.018 + random() * 0.05;
      const length = Math.min(data.length - start, Math.floor(duration * rate));
      const amplitude = 0.03 + random() ** 3 * 0.13;
      let phase = 0;
      for (let k = 0; k < length; k += 1) {
        const t = k / length;
        phase += (TAU * frequency * (1 + t * 0.55)) / rate;
        data[start + k] += Math.sin(phase) * Math.sin(Math.PI * t) * (1 - t) * amplitude;
      }
    }
  });
}

export function cricketNoise(context, seconds = 9) {
  return loopBuffer(context, seconds, (data, channel, rate) => {
    const random = createRandom(97);
    const singers = [[4380, 0.62, 0.9], [4710, 0.71, 0.25], [4120, 0.83, 0.5], [4950, 0.54, 0.12]];
    singers.forEach(([frequency, period, pan], index) => {
      const gain = (channel ? pan : 1 - pan) * (index ? 0.1 : 0.16);
      let start = random() * period;
      while (start < seconds) {
        for (let pulse = 0; pulse < 3; pulse += 1) {
          const from = Math.floor((start + pulse * 0.036) * rate);
          const length = Math.floor(0.021 * rate);
          for (let k = 0; k < length && from + k < data.length; k += 1) {
            data[from + k] += Math.sin((TAU * (frequency - (k / length) * 90) * k) / rate) * Math.sin((Math.PI * k) / length) ** 2 * gain;
          }
        }
        start += period * (0.94 + random() * 0.12);
      }
    });
  });
}

export function impulseResponse(context, { seconds, brightness, echoes, predelay }) {
  return createBuffer(context, seconds * 1.15, (data, channel, rate) => {
    const random = createRandom(151 + channel);
    const start = Math.floor(predelay * rate);
    let [first, second] = [0, 0];
    let [openness, loudness] = [0, 0];
    for (let k = start; k < data.length; k += 1) {
      if ((k - start) % 48 === 0) {
        const t = (k - start) / rate;
        openness = brightness * Math.exp((-3.2 * t) / seconds) + 0.012;
        loudness = (Math.min(1, t / 0.045) * Math.exp((-6.9 * t) / seconds)) / Math.sqrt(openness);
      }
      first += (random() * 2 - 1 - first) * openness;
      second += (first - second) * Math.min(1, openness * 1.6);
      data[k] = second * loudness;
    }
    for (const [time, gain] of echoes) {
      const centre = Math.floor((time + (channel ? 0.0017 : 0)) * rate);
      for (let k = 0; k < 240; k += 1) data[centre + k] += (random() * 2 - 1) * gain * Math.exp(-k / 50);
    }
  });
}
