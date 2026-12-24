export function readPath(state, path) {
  return path.split('.').reduce((value, key) => value?.[key], state);
}

export function createBindings(app) {
  const entries = [];

  const run = (entry) => {
    const value = readPath(app.state, entry.path);
    const key = entry.key(value);
    if (Object.is(key, entry.last)) return;
    entry.last = key;
    entry.callback(value);
  };

  return {
    watch(path, callback, key = (value) => value) {
      const entry = { path, callback, key, last: Symbol('initial') };
      entries.push(entry);
      run(entry);
    },
    refresh(path) {
      for (const entry of entries) {
        if (!path || entry.path === path || path.startsWith(`${entry.path}.`) || entry.path.startsWith(`${path}.`)) run(entry);
      }
    },
  };
}
