import * as THREE from 'three';

const DOOR = [[-3.1, 0, 28.8], [3.1, 0, 28.8], [3.1, 12.2, 28.8], [-3.1, 12.2, 28.8]].map((p) => new THREE.Vector3(...p));
const ARCH = [[-4.1, 0, 21.2], [4.1, 0, 21.2], [4.1, 17, 21.2], [-4.1, 17, 21.2]].map((p) => new THREE.Vector3(...p));
const OCULUS = Array.from({ length: 12 }, (_, k) => new THREE.Vector3(4.9 * Math.cos((k * Math.PI) / 6), 44.9, 4.9 * Math.sin((k * Math.PI) / 6)));

export function insideRotunda(p) {
  if (p.y > 44.2 || p.y < -0.4) return false;
  const radius = Math.hypot(p.x, p.z);
  const dome = p.y > 21.7 ? Math.sqrt(Math.max(23.4 ** 2 - (p.y - 21.7) ** 2, 4.5 ** 2)) : 26.6;
  return radius < dome;
}

export function insidePassage(p) {
  return Math.abs(p.x) < 4.2 && p.z > 20 && p.z < 28.8 && p.y > -0.4 && p.y < 17.2;
}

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

export class View {
  constructor(pass, { pixelError = 1, forceLevel, zones } = {}) {
    this.pass = pass;
    this.pixelError = pixelError;
    this.forceLevel = forceLevel;
    this.zones = zones;
    this.position = new THREE.Vector3();
    this.frustum = new THREE.Frustum();
    this.matrix = new THREE.Matrix4();
    this.pixelsPerRadian = 1000;
    this.portals = {};
    this.hidden = new Set();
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
    const portals = this.portals[zone];
    return portals === undefined || portals.some((portal) => portal.touches(sphere));
  }
}

function portalsFrom(position) {
  if (insideRotunda(position)) {
    const outside = [new PortalVolume(position, DOOR), new PortalVolume(position, OCULUS)];
    return { exterior: outside, city: outside };
  }
  if (insidePassage(position)) return {};
  const inward = [];
  if (position.z > 28.8 && position.y < 40) inward.push(new PortalVolume(position, DOOR));
  if (position.y > 44) inward.push(new PortalVolume(position, OCULUS));
  return { interior: inward, passage: position.z > 27 ? inward : [] };
}
