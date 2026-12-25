import * as THREE from 'three';
import {
  DOOR_HALF_WIDTH, Z_DOOR_TOP, DOOR_WALL_Y, OCULUS_R, Z_OCULUS_RIM, Z_SPRINGING, ROTUNDA_R, APSE_CENTRE_R, APSE_R, COFFER_ROWS_DEPTH, ENTRANCE_HALF_WIDTH, Z_ENTRANCE_ARCH_SPRINGING,
} from '../dims.json';

const DOOR_FRONT = -DOOR_WALL_Y[0] + 0.2;
const DOOR = [[-1, 0], [1, 0], [1, 1], [-1, 1]].map(([side, up]) => new THREE.Vector3(side * (DOOR_HALF_WIDTH + 0.17), up * (Z_DOOR_TOP + 0.3), DOOR_FRONT));
const OCULUS = Array.from({ length: 12 }, (_, k) => new THREE.Vector3((OCULUS_R + 0.44) * Math.cos((k * Math.PI) / 6), Z_OCULUS_RIM + 0.05, (OCULUS_R + 0.44) * Math.sin((k * Math.PI) / 6)));
const PASSAGE = { halfWidth: ENTRANCE_HALF_WIDTH + 0.2, top: Z_ENTRANCE_ARCH_SPRINGING + ENTRANCE_HALF_WIDTH };

export const RECESS_R = APSE_CENTRE_R + APSE_R + 0.27;
export const COFFER_R = ROTUNDA_R + COFFER_ROWS_DEPTH[0] + 0.5;

export function insideRotunda(p) {
  if (p.y > Z_OCULUS_RIM - 0.65 || p.y < -0.4) return false;
  const radius = Math.hypot(p.x, p.z);
  const dome = p.y > Z_SPRINGING ? Math.sqrt(Math.max(COFFER_R ** 2 - (p.y - Z_SPRINGING) ** 2, OCULUS_R ** 2)) : RECESS_R;
  return radius < dome;
}

export function insidePassage(p) {
  return Math.abs(p.x) < PASSAGE.halfWidth && p.z > ROTUNDA_R - 1.8 && p.z < DOOR_FRONT && p.y > -0.4 && p.y < PASSAGE.top;
}

export const INNER_ZONES = ['interior', 'passage', 'furnishing', 'ancient'];
export const OUTSIDE_ZONES = ['exterior', 'ground', 'grass', 'landscape', 'piazza', 'antiquity', 'forecourt'];

export class PortalVolume {
  constructor(position, polygon) {
    this.planes = [];
    const centre = polygon.reduce((sum, p) => sum.add(p), new THREE.Vector3()).divideScalar(polygon.length);
    const edge = new THREE.Vector3();
    const toCorner = new THREE.Vector3();
    polygon.forEach((corner, k) => {
      edge.subVectors(polygon[(k + 1) % polygon.length], corner);
      toCorner.subVectors(corner, position);
      const normal = new THREE.Vector3().crossVectors(toCorner, edge).normalize();
      if (normal.lengthSq() < 0.5) return;
      const plane = new THREE.Plane().setFromNormalAndCoplanarPoint(normal, position);
      if (plane.distanceToPoint(centre) < 0) plane.negate();
      this.planes.push(plane);
    });
  }

  touches(sphere) {
    return this.planes.every((plane) => plane.distanceToPoint(sphere.center) > -sphere.radius);
  }
}

const WALL_PIECE = { architecture: 1, furnishing: 4 };

/** The sun reaches the interior only through the oculus and the door. */
export class SunShaft {
  constructor(direction) {
    this.direction = direction;
    this.openings = [{ centre: new THREE.Vector3(0, Z_OCULUS_RIM, 0), radius: OCULUS_R + 0.4 }];
    if (direction.z > 0) this.openings.push({ centre: new THREE.Vector3(0, Z_DOOR_TOP / 2, DOOR_FRONT), radius: Math.hypot(DOOR_HALF_WIDTH, Z_DOOR_TOP / 2) });
  }

  /** Large pieces always count, because only together they close the building. */
  casts(sphere, zone) {
    if (!INNER_ZONES.includes(zone)) return true;
    return sphere.radius > (zone === 'furnishing' ? WALL_PIECE.furnishing : WALL_PIECE.architecture) || this.touches(sphere);
  }

  touches({ center, radius }) {
    return this.openings.some((opening) => {
      const offset = center.clone().sub(opening.centre);
      return offset.addScaledVector(this.direction, -offset.dot(this.direction)).length() < opening.radius + radius;
    });
  }
}

export class View {
  constructor(pass, { pixelError = 1, forceLevel, minPixels = 0 } = {}) {
    this.pass = pass;
    this.pixelError = pixelError;
    this.forceLevel = forceLevel;
    this.minPixels = minPixels;
    this.position = new THREE.Vector3();
    this.frustum = new THREE.Frustum();
    this.matrix = new THREE.Matrix4();
    this.pixelsPerRadian = 1000;
    this.portals = {};
    this.hidden = new Set();
    this.shaft = null;
    this.open = false;
  }

  aim(camera, height, open) {
    camera.updateMatrixWorld();
    this.position.setFromMatrixPosition(camera.matrixWorld);
    this.matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    this.frustum.setFromProjectionMatrix(this.matrix);
    this.pixelsPerRadian = camera.isPerspectiveCamera ? height / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))) : 1000;
    this.open = open;
    this.portals = open ? {} : portalsFrom(this.position);
    return this;
  }

  accepts(sphere, zone) {
    if (this.hidden.has(zone)) return false;
    if (!this.frustum.intersectsSphere(sphere)) return false;
    if (this.shaft && !this.shaft.casts(sphere, zone)) return false;
    if (sphere.radius * this.pixelsPerRadian < this.minPixels * this.position.distanceTo(sphere.center)) return false;
    const portals = this.portals[zone];
    return portals === undefined || portals.some((portal) => portal.touches(sphere));
  }
}

function portalsFrom(position) {
  if (insideRotunda(position)) {
    const outside = [new PortalVolume(position, DOOR), new PortalVolume(position, OCULUS)];
    return Object.fromEntries(OUTSIDE_ZONES.map((zone) => [zone, outside]));
  }
  if (insidePassage(position)) return {};
  const inward = [];
  if (position.z > DOOR_FRONT && position.y < 40) inward.push(new PortalVolume(position, DOOR));
  if (position.y > 44) inward.push(new PortalVolume(position, OCULUS));
  return { interior: inward, furnishing: inward, ancient: inward, passage: position.z > ROTUNDA_R ? inward : [] };
}
