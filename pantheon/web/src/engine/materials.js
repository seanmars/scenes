const DEFAULTS = { dark: [1, 1, 1], rough: [1, 0], metal: 0, porosity: 0.6, era: 0, kind: 0, gain: [1, 1, 1], bump: 1, detail: 0.5 };

export const ERA = { none: 0, stucco: 1, gilded: 2, marble: 3, dome: 4, bronze: 5, paving: 6, veneer: 7 };
export const KIND = { solid: 0, window: 1, lamp: 2, water: 3, leaf: 4, distant: 5 };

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
  porphyry_red: { porosity: 0.1, rough: [0.8, 0], detail: 0.15 },
  marble_green: { porosity: 0.1, rough: [0.8, 0], detail: 0.15 },
  marble_white: { porosity: 0.3, detail: 0.35 },
  marble_pavonazzetto: { porosity: 0.15, rough: [0.85, 0], detail: 0.15 },
  marble_giallo: { porosity: 0.15, rough: [0.85, 0], detail: 0.15 },
  panel_attic: { porosity: 0.15, detail: 0.15 },
  ornament_cornice: { porosity: 0.3 },
  mosaic_apse: { metal: 0.5, porosity: 0.1 },
  bronze_patina: { metal: 0.9, porosity: 0.1, era: ERA.bronze, detail: 0.3 },
  wood_beam: { porosity: 1 },
  void_dark: { porosity: 0 },
};

export function materialSettings(name) {
  return { ...DEFAULTS, ...TABLE[name] };
}

export function defineMaterial(name, settings) {
  TABLE[name] = { ...TABLE[name], ...settings };
}
