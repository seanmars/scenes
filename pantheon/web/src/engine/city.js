import { defineMaterial, KIND } from './materials.js';

export function registerCity() {
  const materials = {
    stucco: { porosity: 0.9, detail: 0.6 },
    shutter_wood: { porosity: 0.6 },
    window_glass: { kind: KIND.window, detail: 0 },
    shop_glass: { kind: KIND.window, detail: 0 },
    water: { kind: KIND.water, detail: 0 },
    lamp_glow: { kind: KIND.lamp, detail: 0 },
    foliage: { porosity: 0.2 },
    canvas_cream: { porosity: 0.8 },
    iron_black: { porosity: 0.1, rough: [0.8, 0] },
    city_far: { kind: KIND.distant, porosity: 0.8, detail: 0 },
  };
  for (const [name, settings] of Object.entries(materials)) defineMaterial(name, settings);
}

export const cityZone = () => 'city';
