import * as THREE from 'three';

const EYE = 1.68;
const BODY = 0.38;
const WAIST = 0.85;
const MOVE_KEYS = { KeyW: [0, 0, 1], KeyS: [0, 0, -1], KeyA: [-1, 0, 0], KeyD: [1, 0, 0], Space: [0, 1, 0], ShiftLeft: [0, -1, 0], ShiftRight: [0, -1, 0] };
const LOOK_KEYS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
const TEXT_FIELDS = 'input, textarea, select, [contenteditable]';

export class CollisionField {
  constructor(bytes, meta) {
    this.bytes = bytes;
    Object.assign(this, meta);
  }

  distance(x, y, z) {
    const [dx, dy, dz] = this.dims;
    const u = (x - this.low[0]) / this.spacing;
    const v = (y - this.low[1]) / this.spacing;
    const w = (z - this.low[2]) / this.spacing;
    if (u < 0 || v < 0 || w < 0 || u >= dx - 1 || v >= dy - 1 || w >= dz - 1) return this.reach;
    const [i, j, k] = [Math.floor(u), Math.floor(v), Math.floor(w)];
    const [fx, fy, fz] = [u - i, v - j, w - k];
    const at = i + dx * (j + dy * k);
    const b = this.bytes;
    const row = (o) => b[o] * (1 - fx) + b[o + 1] * fx;
    const low = row(at) * (1 - fy) + row(at + dx) * fy;
    const high = row(at + dx * dy) * (1 - fy) + row(at + dx * dy + dx) * fy;
    return ((low * (1 - fz) + high * fz) / 255) * this.reach;
  }

  push(position, radius, flat) {
    for (let round = 0; round < 3; round++) {
      const d = this.distance(position.x, position.y, position.z);
      if (d >= radius) return;
      const e = 0.3;
      const gx = this.distance(position.x + e, position.y, position.z) - this.distance(position.x - e, position.y, position.z);
      const gy = flat ? 0 : this.distance(position.x, position.y + e, position.z) - this.distance(position.x, position.y - e, position.z);
      const gz = this.distance(position.x, position.y, position.z + e) - this.distance(position.x, position.y, position.z - e);
      const length = Math.hypot(gx, gy, gz);
      if (length < 1e-4) return;
      const amount = (radius - d + 0.01) / length;
      position.x += gx * amount;
      position.y += gy * amount;
      position.z += gz * amount;
    }
  }
}

export class Terrain {
  constructor(grid) {
    Object.assign(this, grid);
  }

  height(x, z) {
    const last = this.count - 1.001;
    const u = THREE.MathUtils.clamp((x - this.low) / this.spacing, 0, last);
    const v = THREE.MathUtils.clamp((z - this.low) / this.spacing, 0, last);
    const [i, j] = [Math.floor(u), Math.floor(v)];
    const at = i + j * this.count;
    const row = (k) => this.heights[k] + (this.heights[k + 1] - this.heights[k]) * (u - i);
    return (row(at) + (row(at + this.count) - row(at)) * (v - j)) / 100;
  }
}

function groundHeight(x, z, terrain) {
  const onPodium = Math.hypot(x, z) < 27 || (Math.abs(x) < 17.1 && z > 20 && z < 49.6);
  if (onPodium) return 0;
  const step = Math.max(Math.abs(x) - 17.1, z - 49.6);
  return z > 34 && step < 0.72 ? -0.45 * Math.min(Math.max(step, 0) / 0.7, 1) : terrain.height(x, z);
}

export class Controls {
  constructor(camera, element, state, collision, terrain) {
    Object.assign(this, { camera, element, state, collision, terrain });
    this.yaw = 0;
    this.pitch = 0;
    this.targetYaw = 0;
    this.targetPitch = 0;
    this.fov = this.targetFov = 60;
    this.velocity = new THREE.Vector3();
    this.fall = 0;
    this.keys = new Set();
    this.touch = { x: 0, y: 0, z: 0 };
    this.enabled = false;
    this.flight = null;
    this.onTakeOver = null;
    this.onLock = null;
    this.#listen();
  }

  #listen() {
    const { element } = this;
    addEventListener('keydown', (event) => this.#key(event, true));
    addEventListener('keyup', (event) => this.#key(event, false));
    addEventListener('blur', () => this.keys.clear());
    element.addEventListener('pointerdown', (event) => this.#press(event));
    element.addEventListener('pointermove', (event) => this.#drag(event));
    element.addEventListener('pointerup', (event) => this.#release(event));
    element.addEventListener('pointercancel', () => (this.press = null));
    element.addEventListener('contextmenu', (event) => event.preventDefault());
    element.addEventListener('wheel', (event) => {
      event.preventDefault();
      if (!this.enabled) return;
      const lines = event.deltaMode === 1 ? 32 : 1;
      this.zoom(Math.exp(THREE.MathUtils.clamp(event.deltaY * lines, -240, 240) * 0.0011));
    }, { passive: false });
    document.addEventListener('pointerlockchange', () => {
      this.locked = document.pointerLockElement === element;
      this.onLock?.(this.locked);
    });
    document.addEventListener('mousemove', (event) => {
      if (this.locked && this.enabled) this.look(event.movementX, event.movementY);
    });
  }

  #key(event, down) {
    if (event.target instanceof Element && event.target.closest(TEXT_FIELDS)) return;
    if (!(event.code in MOVE_KEYS) && !(event.code in LOOK_KEYS)) return;
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.code === 'Space' || event.code in LOOK_KEYS) event.preventDefault();
    if (down) this.keys.add(event.code);
    else this.keys.delete(event.code);
  }

  #press(event) {
    if (!this.enabled || this.locked || event.pointerType === 'touch') return;
    if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
    this.press = { x: event.clientX, y: event.clientY, moved: 0, time: performance.now() };
    this.element.setPointerCapture(event.pointerId);
  }

  #drag(event) {
    if (!this.press || this.locked) return;
    const dx = event.clientX - this.press.x;
    const dy = event.clientY - this.press.y;
    this.press.moved += Math.abs(dx) + Math.abs(dy);
    this.press.x = event.clientX;
    this.press.y = event.clientY;
    if (this.press.moved > 4) this.look(dx * 1.4, dy * 1.4);
  }

  #release(event) {
    if (!this.press) return;
    const click = this.press.moved <= 4 && performance.now() - this.press.time < 350;
    this.press = null;
    if (click && event.button === 0) this.lock();
  }

  lock() {
    const request = this.element.requestPointerLock?.();
    request?.catch?.(() => {});
  }

  look(dx, dy) {
    if (Math.abs(dx) + Math.abs(dy) > 0.5) this.#takeOver();
    const rate = 0.0021 * this.state.sensitivity * (this.fov / 60);
    this.targetYaw -= dx * rate;
    this.targetPitch = THREE.MathUtils.clamp(this.targetPitch - dy * rate * (this.state.invertY ? -1 : 1), -1.553, 1.553);
  }

  zoom(factor) {
    this.targetFov = THREE.MathUtils.clamp(this.targetFov * factor, 8, 100);
    this.onZoom?.(this.targetFov);
  }

  #takeOver() {
    if (!this.flight) return;
    const { reject } = this.flight;
    this.#syncAngles();
    this.flight = null;
    this.onTakeOver?.();
    reject(new Error('interrupted'));
  }

  #syncAngles() {
    const direction = new THREE.Vector3(0, 0, -1).applyQuaternion(this.camera.quaternion);
    this.yaw = this.targetYaw = Math.atan2(-direction.x, -direction.z);
    this.pitch = this.targetPitch = Math.asin(THREE.MathUtils.clamp(direction.y, -1, 1));
    this.velocity.set(0, 0, 0);
  }

  place(position, target, fov) {
    this.camera.position.set(...position);
    this.camera.up.set(0, 1, 0);
    this.camera.lookAt(...target);
    if (fov) this.fov = this.targetFov = fov;
    this.flight = null;
    this.#syncAngles();
  }

  flyTo({ position, target, fov, duration = 3, path = [] }) {
    this.flight?.reject(new Error('replaced'));
    const start = this.camera.position.clone();
    const end = new THREE.Vector3(...position);
    const points = [start, ...path.map((p) => new THREE.Vector3(...(Array.isArray(p) ? p : [p.x, p.y, p.z]))), end];
    const curve = points.length > 2 ? new THREE.CatmullRomCurve3(points, false, 'centripetal') : new THREE.LineCurve3(start, end);
    const look = new THREE.Matrix4().lookAt(end, new THREE.Vector3(...target), new THREE.Vector3(0, 1, 0));
    const flight = { curve, path: points.length > 2, from: this.camera.quaternion.clone(), to: new THREE.Quaternion().setFromRotationMatrix(look), fromFov: this.fov, toFov: fov ?? this.fov, duration: Math.max(duration, 0.01), time: 0 };
    return new Promise((resolve, reject) => {
      Object.assign(flight, { resolve, reject });
      this.flight = flight;
      this.keys.clear();
    });
  }

  #fly(dt) {
    const flight = this.flight;
    flight.time = Math.min(flight.time + dt / flight.duration, 1);
    const t = flight.time;
    const eased = t * t * t * (t * (6 * t - 15) + 10);
    flight.curve.getPointAt(eased, this.camera.position);
    const goal = flight.to;
    if (flight.path) {
      const tangent = flight.curve.getTangentAt(Math.min(eased + 0.02, 1));
      tangent.y *= 0.45;
      const along = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().lookAt(new THREE.Vector3(), tangent, new THREE.Vector3(0, 1, 0)));
      const leave = THREE.MathUtils.smoothstep(eased, 0, 0.25);
      const arrive = THREE.MathUtils.smoothstep(eased, 0.55, 1);
      this.camera.quaternion.copy(flight.from).slerp(along, leave).slerp(goal, arrive);
    } else {
      this.camera.quaternion.copy(flight.from).slerp(goal, eased);
    }
    level(this.camera.quaternion);
    this.fov = this.targetFov = THREE.MathUtils.lerp(flight.fromFov, flight.toFov, eased);
    if (t >= 1) {
      this.flight = null;
      this.#syncAngles();
      this.onZoom?.(this.targetFov);
      flight.resolve();
    }
  }

  update(dt) {
    if (this.flight) {
      const moving = [...this.keys].some((code) => code in MOVE_KEYS) || this.touch.x || this.touch.z;
      if (moving && this.enabled) this.#takeOver();
      else {
        this.#fly(dt);
        this.#lens();
        return;
      }
    }
    if (this.enabled) this.#steer(dt);
    const ease = 1 - Math.exp(-dt * 22);
    this.yaw += (this.targetYaw - this.yaw) * ease;
    this.pitch += (this.targetPitch - this.pitch) * ease;
    this.fov += (this.targetFov - this.fov) * (1 - Math.exp(-dt * 9));
    this.camera.quaternion.setFromEuler(new THREE.Euler(this.pitch, this.yaw, 0, 'YXZ'));
    this.#lens();
  }

  #lens() {
    if (Math.abs(this.camera.fov - this.fov) < 1e-3) return;
    this.camera.fov = this.fov;
    this.camera.updateProjectionMatrix();
  }

  #steer(dt) {
    const wish = new THREE.Vector3(this.touch.x, this.touch.y, this.touch.z);
    for (const code of this.keys) {
      if (MOVE_KEYS[code]) wish.add(new THREE.Vector3(...MOVE_KEYS[code]));
      if (LOOK_KEYS[code]) this.look(LOOK_KEYS[code][0] * dt * 620, LOOK_KEYS[code][1] * dt * 620);
    }
    const walking = this.state.mode === 'walk';
    const speed = walking ? Math.min(this.state.speed, 4.5) : this.state.speed;
    const flat = new THREE.Vector3(wish.x, 0, wish.z);
    if (flat.lengthSq() > 1) flat.normalize();
    const sin = Math.sin(this.yaw);
    const cos = Math.cos(this.yaw);
    const goal = new THREE.Vector3(flat.x * cos - flat.z * sin, walking ? 0 : THREE.MathUtils.clamp(wish.y, -1, 1) * 0.8, -flat.x * sin - flat.z * cos).multiplyScalar(speed);
    this.velocity.lerp(goal, 1 - Math.exp(-dt * (goal.lengthSq() > 0 ? 7 : 9)));
    if (this.velocity.lengthSq() < 1e-6) this.velocity.set(0, 0, 0);
    const travel = this.velocity.clone().multiplyScalar(dt);
    const steps = Math.min(Math.ceil(travel.length() / 0.18), 40);
    for (let k = 0; k < steps; k++) {
      this.camera.position.addScaledVector(travel, 1 / steps);
      if (!this.state.noclip) this.#collide(walking);
    }
    if (walking) this.#walk(dt, wish.y > 0.5);
    this.#bound();
  }

  #collide(walking) {
    const { position } = this.camera;
    this.collision.push(position, BODY, walking);
    if (!walking) return;
    position.y -= WAIST;
    this.collision.push(position, BODY, true);
    position.y += WAIST;
  }

  #walk(dt, jump) {
    const { position } = this.camera;
    const floor = groundHeight(position.x, position.z, this.terrain) + EYE;
    if (position.y > floor + 0.02) {
      this.fall -= 9.81 * dt;
      position.y = Math.max(position.y + this.fall * dt, floor);
      if (position.y === floor) this.fall = 0;
      return;
    }
    this.fall = jump ? 3.1 : 0;
    position.y = jump ? floor + 0.03 : position.y + (floor - position.y) * (1 - Math.exp(-dt * 14));
  }

  #bound() {
    const { position } = this.camera;
    const reach = Math.hypot(position.x, position.z);
    if (reach > 420) position.multiplyScalar(420 / reach);
    position.y = THREE.MathUtils.clamp(position.y, groundHeight(position.x, position.z, this.terrain) + (this.state.noclip ? 0.25 : 0.42), 260);
  }
}

function level(quaternion) {
  const euler = new THREE.Euler().setFromQuaternion(quaternion, 'YXZ');
  euler.z = 0;
  quaternion.setFromEuler(euler);
}
