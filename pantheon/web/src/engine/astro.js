import * as THREE from 'three';

export const LATITUDE = THREE.MathUtils.degToRad(41.8986);
const AXIS_OFFSET = THREE.MathUtils.degToRad(5.5);
const OBLIQUITY = THREE.MathUtils.degToRad(23.44);
const SYNODIC_MONTH = 29.530588;
const FIRST_NEW_MOON_2026 = 18.83;

export function declination(day) {
  return Math.asin(Math.sin(OBLIQUITY) * Math.sin(eclipticLongitude(day)));
}

export function eclipticLongitude(day) {
  return ((day - 79.6) / 365.2422) * Math.PI * 2;
}

function horizontal(decl, hourAngle) {
  const sinAltitude = Math.sin(LATITUDE) * Math.sin(decl) + Math.cos(LATITUDE) * Math.cos(decl) * Math.cos(hourAngle);
  const altitude = Math.asin(sinAltitude);
  const azimuth = Math.atan2(-Math.sin(hourAngle) * Math.cos(decl), Math.sin(decl) * Math.cos(LATITUDE) - Math.cos(decl) * Math.cos(hourAngle) * Math.sin(LATITUDE));
  return { altitude, azimuth: (azimuth + Math.PI * 2) % (Math.PI * 2) };
}

export function toScene(azimuth, altitude, target) {
  const a = azimuth + AXIS_OFFSET;
  return target.set(-Math.sin(a) * Math.cos(altitude), Math.sin(altitude), Math.cos(a) * Math.cos(altitude));
}

export function headingOf(direction) {
  return THREE.MathUtils.euclideanModulo(THREE.MathUtils.radToDeg(Math.atan2(-direction.x, direction.z) - AXIS_OFFSET), 360);
}

export function daylight(day) {
  const cosine = -Math.tan(LATITUDE) * Math.tan(declination(day));
  const half = (Math.acos(THREE.MathUtils.clamp(cosine, -1, 1)) * 12) / Math.PI;
  return { sunrise: 12 - half, sunset: 12 + half };
}

export function sunAt(day, hour, target) {
  const fine = day + (hour - 12) / 24;
  const position = horizontal(declination(fine), ((hour - 12) / 12) * Math.PI);
  toScene(position.azimuth, position.altitude, target);
  return position;
}

export function moonAt(day, hour, target) {
  const fine = day + (hour - 12) / 24;
  const age = (((fine - FIRST_NEW_MOON_2026) / SYNODIC_MONTH) % 1 + 1) % 1;
  const longitude = eclipticLongitude(fine) + age * Math.PI * 2;
  const latitude = THREE.MathUtils.degToRad(5.1) * Math.sin(longitude * 1.0 + 2.1);
  const decl = Math.asin(Math.sin(latitude) * Math.cos(OBLIQUITY) + Math.cos(latitude) * Math.sin(OBLIQUITY) * Math.sin(longitude));
  const rightAscension = Math.atan2(Math.sin(longitude) * Math.cos(OBLIQUITY) - Math.tan(latitude) * Math.sin(OBLIQUITY), Math.cos(longitude));
  const sunLongitude = eclipticLongitude(fine);
  const sunRightAscension = Math.atan2(Math.sin(sunLongitude) * Math.cos(OBLIQUITY), Math.cos(sunLongitude));
  const hourAngle = ((hour - 12) / 12) * Math.PI + sunRightAscension - rightAscension;
  const position = horizontal(decl, hourAngle);
  toScene(position.azimuth, position.altitude, target);
  return { ...position, phase: 0.5 - 0.5 * Math.cos(age * Math.PI * 2), age, sidereal: ((hour - 12) / 12) * Math.PI + sunRightAscension };
}
