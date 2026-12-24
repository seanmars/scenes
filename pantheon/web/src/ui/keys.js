const TEXT_FIELDS = 'input, textarea, select, [contenteditable]';

export function bindKeys(actions, isActive) {
  const onKeyDown = (event) => {
    if (event.ctrlKey || event.altKey || event.metaKey || event.repeat || !isActive(event)) return;
    if (event.target instanceof Element && event.target.closest(TEXT_FIELDS)) return;
    const digit = /^Digit([1-9])$/.exec(event.code);
    const action = digit ? () => actions.Digit(Number(digit[1]) - 1) : actions[event.code];
    if (!action) return;
    if (event.code === 'Tab' || event.code === 'F1') event.preventDefault();
    action();
  };
  window.addEventListener('keydown', onKeyDown);
  return () => window.removeEventListener('keydown', onKeyDown);
}
