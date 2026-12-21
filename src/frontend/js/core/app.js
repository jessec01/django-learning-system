'use strict';

/**
 * Global bootstrap.
 *
 * Responsibilities:
 *   - Detect demo mode (?demo) and load the mock API adapter.
 *   - Manage global UI (toast/alert container).
 *   - Emit Events.APP_READY once views may safely bind to the DOM.
 *
 * Code is in English; user-facing strings are in Spanish.
 */

(function () {
  const params = new URLSearchParams(window.location.search);
  const isDemo = params.has('demo');

  function ensureToastRoot() {
    if (document.getElementById('toast-root')) return;
    const root = document.createElement('div');
    root.id = 'toast-root';
    root.className = 'fixed top-4 right-4 z-50 flex flex-col items-end gap-2';
    root.setAttribute('aria-live', 'polite');
    document.body.appendChild(root);
  }

  function showToast(detail) {
    if (!detail || !detail.message) return;
    const type = detail.type || 'info';
    const duration = detail.duration || 4000;

    const toast = document.createElement('div');
    toast.className = 'toast toast--' + type;
    toast.setAttribute('role', 'status');
    toast.textContent = detail.message;

    document.getElementById('toast-root').appendChild(toast);

    window.setTimeout(function () {
      toast.classList.add('toast--out');
      window.setTimeout(function () {
        toast.remove();
      }, 300);
    }, duration);
  }

  function emitReady() {
    window.__APP_READY__ = true;
    AppBus.emit(Events.APP_READY);
  }

  function init() {
    ensureToastRoot();
    AppBus.on(Events.NOTIFY, showToast);

    if (isDemo) {
      const script = document.createElement('script');
      script.src = 'demo/api.mock.js';
      script.onload = emitReady;
      script.onerror = function () {
        console.error('[demo] Could not load demo/api.mock.js');
        emitReady();
      };
      document.head.appendChild(script);
    } else {
      emitReady();
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
