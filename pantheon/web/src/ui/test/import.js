import * as THREE from 'three';
import { createUI } from '../index.js';
import { createOverlays } from '../overlays.js';
import { VIEWS, HOTSPOTS, TOURS, TIMELINE } from '../../content/index.js';
import { createAudio } from '../../audio/index.js';
console.log(typeof createUI, typeof createOverlays, typeof createAudio, THREE.REVISION, VIEWS.length, HOTSPOTS.length, TOURS.length, TIMELINE.length);
window.__ready = true;
