const PRESETS = {
  clear: { cloudCover: 0.16, cloudDensity: 0.45, cloudType: 0.9, haze: 0.18, fog: 0, rain: 0, snow: 0, storm: 0, wind: 0.2 },
  fair: { cloudCover: 0.46, cloudDensity: 0.62, cloudType: 1, haze: 0.22, fog: 0, rain: 0, snow: 0, storm: 0, wind: 0.35 },
  overcast: { cloudCover: 0.97, cloudDensity: 0.7, cloudType: 0.25, haze: 0.4, fog: 0.03, rain: 0, snow: 0, storm: 0, wind: 0.35 },
  rain: { cloudCover: 1, cloudDensity: 0.85, cloudType: 0.3, haze: 0.6, fog: 0.1, rain: 0.65, snow: 0, storm: 0, wind: 0.45 },
  storm: { cloudCover: 1, cloudDensity: 1, cloudType: 0.8, haze: 0.6, fog: 0.08, rain: 1, snow: 0, storm: 1, wind: 0.95 },
  fog: { cloudCover: 0.8, cloudDensity: 0.4, cloudType: 0.1, haze: 0.9, fog: 1, rain: 0, snow: 0, storm: 0, wind: 0.08 },
  snow: { cloudCover: 1, cloudDensity: 0.6, cloudType: 0.15, haze: 0.45, fog: 0.1, rain: 0, snow: 0.8, storm: 0, wind: 0.25 },
};

export class Weather {
  constructor(name = 'clear') {
    this.values = { ...PRESETS[name], windDir: 0.7 };
    this.wetness = 0;
    this.puddle = 0;
    this.snowCover = 0;
    this.name = name;
  }

  set(name, instant = false) {
    this.name = name;
    if (!instant) return;
    Object.assign(this.values, PRESETS[name]);
    this.wetness = this.puddle = this.values.rain > 0 ? 1 : 0;
    this.snowCover = this.values.snow > 0 ? 1 : 0;
  }

  update(dt) {
    const target = PRESETS[this.name];
    const ease = 1 - Math.exp(-dt / 2.6);
    for (const key of Object.keys(target)) this.values[key] += (target[key] - this.values[key]) * ease;
    const { rain, snow } = this.values;
    this.wetness = approach(this.wetness, Math.min(rain * 2.5 + snow * 0.5, 1), dt, rain > 0.05 ? 6 : 26);
    this.puddle = approach(this.puddle, Math.min(rain * 1.4, 1), dt, rain > 0.05 ? 14 : 34);
    this.snowCover = approach(this.snowCover, snow > 0.05 ? 1 : 0, dt, snow > 0.05 ? 16 : 12);
  }
}

function approach(value, target, dt, seconds) {
  return value + (target - value) * (1 - Math.exp(-dt / seconds));
}
