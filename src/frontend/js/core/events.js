'use strict';

/**
 * Native event bus (EventTarget / CustomEvent).
 *
 * Views communicate with global UI (toasts, modals, state) through AppBus
 * instead of reaching into each other or into app.js directly. This keeps
 * every view decoupled and independently testable.
 */

const AppBus = (function () {
  const target = new EventTarget();

  return {
    /**
     * Subscribe to an event. The handler receives the event's `detail`.
     * @param {string} event
     * @param {(detail: any) => void} handler
     */
    on(event, handler) {
      target.addEventListener(event, function (e) {
        handler(e.detail);
      });
    },

    /**
     * Emit an event with an optional `detail` payload.
     * @param {string} event
     * @param {any} [detail]
     */
    emit(event, detail) {
      target.dispatchEvent(new CustomEvent(event, { detail }));
    },
  };
})();

/**
 * Centralized event names. Add new ones here instead of scattering strings.
 */
const Events = {
  /** Fired by app.js when global bootstrap is done and views may bind. */
  APP_READY: 'app:ready',
  /** Ask the global UI to show a toast/alert. detail: { type, message, duration }. */
  NOTIFY: 'app:notify',
  /** Fired by api.js when the server responds 401 (session expired). */
  AUTH_EXPIRED: 'auth:expired',
};

window.AppBus = AppBus;
window.Events = Events;
