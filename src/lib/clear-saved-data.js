import { t } from './locale.js';

// Everything this site keeps in the browser starts with this prefix: cart, builder state, saved mixtures,
// shipping/invoice draft and the last payment attempt (see the *_KEY constants).
const PREFIX = 'lockout-tagout.';

/** Ask, then remove all of this site's saved data from local and session storage and reload the page. */
export function clearSavedData() {
  if (!window.confirm(t('Clear your cart, saved mixtures and shipping details from this browser? This cannot be undone.'))) return;
  for (const name of ['localStorage', 'sessionStorage']) {
    try {
      const store = window[name];
      for (const key of Object.keys(store)) if (key.startsWith(PREFIX)) store.removeItem(key);
    } catch { /* Storage blocked: nothing saved to clear. */ }
  }
  window.location.reload();
}

/** Keyboard shortcut: Alt+Shift+C (Option+Shift+C on Mac) clears saved data. Not used by Chrome, Edge,
 *  Firefox or Safari. Ignored while typing in a field so it never fires by accident. */
export function installClearShortcut() {
  document.addEventListener('keydown', event => {
    if (!event.altKey || !event.shiftKey || event.ctrlKey || event.metaKey || event.code !== 'KeyC') return;
    if (event.target.closest?.('input, textarea, select, [contenteditable="true"]')) return;
    event.preventDefault();
    clearSavedData();
  });
}
