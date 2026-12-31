'use strict';

/**
 * Global bootstrap.
 *
 * Responsibilities:
 *   - Detect demo mode (?demo) and load the mock API adapter.
 *   - Auth gate: redirect guests away from protected pages and vice versa.
 *   - Hydrate the shared navbar (username, avatar, logout).
 *   - Manage global UI (toasts) and handle auth expiry.
 *   - Emit Events.APP_READY once views may safely bind to the DOM.
 *
 * Code is in English; user-facing strings are in Spanish.
 */

(function () {
  const params = new URLSearchParams(window.location.search);
  const DEMO_KEY = 'dls.demo';
  const isDemo = params.has('demo') || window.sessionStorage.getItem(DEMO_KEY) === '1';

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

  function initials(name) {
    if (!name) return '?';
    const parts = String(name).trim().split(/\s+/).filter(Boolean);
    if (parts.length >= 2) {
      return (parts[0][0] + parts[1][0]).toUpperCase();
    }
    return parts[0].slice(0, 2).toUpperCase();
  }

  function hydrateNavbar() {
    const user = window.Session.getUser();
    const name = user ? user.username || user.email || '' : '';

    document.querySelectorAll('[data-username]').forEach(function (el) {
      el.textContent = name || 'Invitado';
    });
    document.querySelectorAll('[data-avatar]').forEach(function (el) {
      el.textContent = initials(name);
    });

    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
      logoutBtn.addEventListener('click', function () {
        window.Session.clear();
        window.location.replace('login.html');
      });
    }
  }

  function gate() {
    const mode = document.body.getAttribute('data-auth');

    if (mode === 'required' && !window.Session.isAuthenticated()) {
      window.location.replace('login.html');
      return false;
    }
    if (mode === 'guest' && window.Session.isAuthenticated()) {
      window.location.replace('index.html');
      return false;
    }
    return true;
  }

  function handleAuthExpired() {
    window.Session.clear();
    window.location.replace('login.html');
  }

  function emitReady() {
    window.__APP_READY__ = true;
    AppBus.emit(Events.APP_READY);
  }

  function init() {
    ensureToastRoot();
    AppBus.on(Events.NOTIFY, showToast);
    AppBus.on(Events.AUTH_EXPIRED, handleAuthExpired);

    if (!gate()) return;

    hydrateNavbar();

    if (isDemo) {
      window.sessionStorage.setItem(DEMO_KEY, '1');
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
