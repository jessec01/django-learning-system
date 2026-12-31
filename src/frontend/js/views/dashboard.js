'use strict';

/**
 * View logic for index.html (dashboard).
 *
 * Enriches the greeting with the profile name (when available) and renders the
 * static overview cards. Thin view: the data comes from Api.showProfile.
 *
 * Code is in English; user-facing strings are in Spanish.
 */

(function () {
  function setText(selector, text) {
    const el = document.querySelector(selector);
    if (el) el.textContent = text;
  }

  function renderGreeting(profile) {
    if (profile && profile.first_name) {
      setText('[data-greeting]', 'Hola, ' + profile.first_name);
      setText('[data-fullname]', [profile.first_name, profile.last_name].filter(Boolean).join(' '));
      return;
    }
    const user = window.Session.getUser();
    const name = user ? user.username || user.email || '' : '';
    setText('[data-greeting]', name ? 'Hola, ' + name : 'Bienvenido');
    setText('[data-fullname]', name);
  }

  async function load() {
    try {
      const profile = await Api.showProfile();
      renderGreeting(profile);
    } catch (err) {
      renderGreeting(null);
    }
  }

  function boot() {
    renderGreeting(null);
    load();
  }

  if (window.__APP_READY__) {
    boot();
  } else {
    AppBus.on(Events.APP_READY, boot);
  }
})();
