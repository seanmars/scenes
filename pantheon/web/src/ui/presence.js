const QUIET_AFTER = 4500;
const LOCKED_QUIET_AFTER = 2200;
const NEWS_TIME = 3600;
const HINT_TRAVEL = 4;
const HINT_TIME = 14;
const INTRO_TIME = 9;
const STILL_STEP = 0.004;

const spotOf = ({ position }) => (Array.isArray(position) ? position.slice() : [position.x, position.y, position.z]);
const between = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

function createHintLife(app, host, wake) {
  let time = 0;
  let shownTime = 0;
  let origin = null;
  let last = [0, 0, 0];

  function hasSettled(spot) {
    const moved = between(spot, last);
    last = spot;
    return time > INTRO_TIME || (time > 1 && moved < STILL_STEP);
  }

  return function update(dt) {
    if (!host.classList.contains('has-hints')) return;
    time += dt;
    const spot = spotOf(app.camera);
    if (!origin && !hasSettled(spot)) return;
    origin ??= spot;
    shownTime += dt;
    if (between(spot, origin) < HINT_TRAVEL && shownTime < HINT_TIME) return;
    host.classList.remove('has-hints');
    wake();
  };
}

export function createPresence(app, host, isBusy) {
  let lastActivity = performance.now();
  let newsTimer = 0;
  const wake = () => { lastActivity = performance.now(); };
  const updateHints = createHintLife(app, host, wake);

  const onPointer = (event) => {
    if (!document.pointerLockElement || event.target !== document.pointerLockElement) wake();
  };
  window.addEventListener('pointermove', onPointer, { passive: true });
  window.addEventListener('pointerdown', onPointer, { passive: true });

  function isInUse() {
    if (isBusy() || host.classList.contains('has-hints') || host.querySelector(':focus-visible')) return true;
    return !app.state.pointerLocked && host.querySelector('.foot :hover, .head :hover, .photo-strip:hover') !== null;
  }

  return {
    wake,
    announce() {
      host.classList.add('has-news');
      clearTimeout(newsTimer);
      newsTimer = setTimeout(() => host.classList.remove('has-news'), NEWS_TIME);
    },
    isShown: () => !host.classList.contains('is-quiet') || host.classList.contains('has-news'),
    update(dt) {
      const limit = app.state.pointerLocked ? LOCKED_QUIET_AFTER : QUIET_AFTER;
      host.classList.toggle('is-quiet', !host.classList.contains('is-title') && !isInUse() && performance.now() - lastActivity > limit);
      updateHints(dt);
    },
    dispose() {
      clearTimeout(newsTimer);
      window.removeEventListener('pointermove', onPointer);
      window.removeEventListener('pointerdown', onPointer);
    },
  };
}
