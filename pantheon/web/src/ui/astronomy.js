const RAD = Math.PI / 180;
export const LATITUDE = 41.9;
export const AXIS_OFFSET = 5.5;
const OBLIQUITY = 23.44;
const HORIZON_REFRACTION = -0.833;

export function declination(day) {
  const n = day - 1 + 0.5;
  const anomaly = (357.53 + 0.98560028 * n) * RAD;
  const longitude = 280.46 + 0.98564736 * n + 1.915 * Math.sin(anomaly) + 0.02 * Math.sin(2 * anomaly);
  return Math.asin(Math.sin(OBLIQUITY * RAD) * Math.sin(longitude * RAD)) / RAD;
}

export function sunAt(day, hour) {
  const delta = declination(day) * RAD;
  const phi = LATITUDE * RAD;
  const angle = (hour - 12) * 15 * RAD;
  const sinElevation = Math.sin(phi) * Math.sin(delta) + Math.cos(phi) * Math.cos(delta) * Math.cos(angle);
  const elevation = Math.asin(Math.min(1, Math.max(-1, sinElevation)));
  const azimuth = Math.atan2(-Math.sin(angle) * Math.cos(delta), Math.sin(delta) * Math.cos(phi) - Math.cos(delta) * Math.sin(phi) * Math.cos(angle));
  return { azimuth: ((azimuth / RAD) % 360 + 360) % 360, elevation: elevation / RAD };
}

export function sunTimes(day) {
  const delta = declination(day) * RAD;
  const phi = LATITUDE * RAD;
  const cosine = (Math.sin(HORIZON_REFRACTION * RAD) - Math.sin(phi) * Math.sin(delta)) / (Math.cos(phi) * Math.cos(delta));
  const half = Math.acos(Math.min(1, Math.max(-1, cosine))) / RAD / 15;
  return { sunrise: 12 - half, sunset: 12 + half };
}

export function skyDirection(azimuth, elevation) {
  const turn = (azimuth + AXIS_OFFSET) * RAD;
  const flat = Math.cos(elevation * RAD);
  return [-Math.sin(turn) * flat, Math.sin(elevation * RAD), Math.cos(turn) * flat];
}
