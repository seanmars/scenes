import * as THREE from 'three';
import { SkySystem } from '../index.js';
const renderer = new THREE.WebGLRenderer();
renderer.setSize(800, 450);
document.body.append(renderer.domElement);
const original = SkySystem.prototype.compilePasses;
SkySystem.prototype.compilePasses = async function () {
  for (const name of ['cloudPass', 'shadowPass', 'volumePass', 'weatherPass', 'milkyWayPass', 'transmittancePass', 'multiScatteringPass', 'skyViewPass', 'skyMapPass', 'probePass']) {
    const t = performance.now();
    await this[name].compile(renderer);
    console.log(name, (performance.now() - t).toFixed(0));
  }
  for (const [name, object] of [['background', this.background], ['stars', this.stars], ['bolt', this.lightning.mesh]]) {
    const t = performance.now();
    await renderer.compileAsync(object, new THREE.PerspectiveCamera());
    console.log(name, (performance.now() - t).toFixed(0));
  }
  window.__ready = true;
};
const sky = new SkySystem(renderer, { quality: 'high' });
