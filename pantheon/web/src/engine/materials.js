const DEFAULTS = { dark: [1, 1, 1], rough: [1, 0], metal: 0, porosity: 0.6, era: 0, kind: 0, gain: [1, 1, 1], bump: 1, detail: 0.5, sheen: 0 };

export const ERA = { none: 0, stucco: 1, gilded: 2, marble: 3, dome: 4, bronze: 5, paving: 6, veneer: 7 };
export const KIND = { solid: 0, lamp: 1, water: 2, leaf: 3, meadow: 4 };

/** Polished slabs are flat: the relief in their normal maps would tear reflections. */
const POLISHED = { bump: 0.3 };

const TABLE = {
  brick_roman: { dark: [0.58, 0.54, 0.53], porosity: 1, era: ERA.stucco, detail: 0.9 },
  marble_weathered: { dark: [0.6, 0.57, 0.53], porosity: 0.75, era: ERA.marble, detail: 0.8 },
  relief_garland: { dark: [0.64, 0.61, 0.57], porosity: 0.75, era: ERA.marble },
  lead_sheet: { dark: [0.7, 0.68, 0.66], porosity: 0.35, era: ERA.gilded, detail: 0.8 },
  roof_tile: { dark: [0.62, 0.6, 0.58], porosity: 1, era: ERA.gilded },
  cobble_sampietrini: { dark: [0.72, 0.72, 0.72], porosity: 0.55, era: ERA.paving, uncut: true },
  paving_portico: { dark: [0.74, 0.72, 0.7], porosity: 0.5, rough: [0.85, 0] },
  dome_concrete: { dark: [0.74, 0.71, 0.67], porosity: 1, era: ERA.dome, detail: 0.8 },
  granite_grey: { porosity: 0.4, rough: [0.8, 0] },
  granite_pink: { porosity: 0.4, rough: [0.8, 0] },
  porphyry_red: { ...POLISHED, porosity: 0.1, rough: [0.8, 0], detail: 0.15 },
  marble_green: { ...POLISHED, porosity: 0.1, rough: [0.8, 0], detail: 0.15 },
  marble_white: { porosity: 0.3, detail: 0.35, bump: 0.6 },
  marble_pavonazzetto: { ...POLISHED, porosity: 0.15, rough: [0.85, 0], detail: 0.15 },
  marble_giallo: { ...POLISHED, porosity: 0.15, rough: [0.85, 0], detail: 0.15 },
  panel_attic: { porosity: 0.15, detail: 0.15 },
  ornament_cornice: { porosity: 0.3 },
  mosaic_apse: { metal: 0.5, porosity: 0.1 },
  bronze_patina: { metal: 0.9, porosity: 0.1, era: ERA.bronze, detail: 0.3 },
  wood_beam: { porosity: 1 },
  void_dark: { porosity: 0 },
  painted_wood: { porosity: 0.6 },
  iron_black: { porosity: 0.1, rough: [0.8, 0] },
  canvas_cream: { porosity: 0.8 },
  lamp_glow: { kind: KIND.lamp, detail: 0 },
  water: { kind: KIND.water, detail: 0 },
  foliage: { kind: KIND.leaf, porosity: 0.2, detail: 0 },
  grass: { kind: KIND.meadow, porosity: 1, detail: 0, bump: 0.8, uncut: true },
  lamp_lens: { kind: KIND.lamp, detail: 0 },
  art_icon_madonna: { metal: 0.25, gain: [2.2, 2.1, 1.9] },
  bronze_door: { era: ERA.bronze },
  brick_yellow: { era: ERA.stucco },
  terracotta_aged: { era: ERA.stucco },
  mosaic_semidome: { era: ERA.stucco, detail: 0 },
};

const FABRICS = [[/^velvet/, 1], [/^(damask|moire)/, 0.4]];
const BRIGHT_METAL = 0.5;

function sheenOf(name) {
  return FABRICS.find(([pattern]) => pattern.test(name))?.[1] ?? 0;
}

/** Dark metal carries a patina, which scatters light. As a pure mirror it would look black. */
function patina(metallic, [r, g, b]) {
  const bright = Math.min((0.2126 * r + 0.7152 * g + 0.0722 * b) / BRIGHT_METAL, 1);
  const gain = 1 + 0.9 * (1 - bright);
  return metallic <= 0.6 ? { metal: metallic } : { metal: metallic * (0.55 + 0.45 * bright), gain: [gain, gain, gain] };
}

/** Registered materials bring their values from textures/interior.json and textures/art.json. */
function registered(name, { metallic, roughness, colour, ground }) {
  if (metallic === undefined) return {};
  const polished = roughness < 0.35;
  return {
    ...patina(metallic, colour),
    sheen: sheenOf(name),
    porosity: Math.min(Math.max(roughness - 0.1, 0.1), 0.9),
    detail: ground ? 0 : polished || metallic > 0.5 ? 0.15 : 0.35,
    ...(polished && metallic < 0.5 && !ground ? POLISHED : {}),
  };
}

export function materialSettings(name, registry = {}) {
  return { ...DEFAULTS, ...registered(name, registry[name] ?? {}), ...TABLE[name] };
}
