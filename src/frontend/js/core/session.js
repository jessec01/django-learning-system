'use strict';

/**
 * Client-side session (auth token + current user).
 *
 * Uses localStorage so the session survives reloads and tab switches.
 * Exposed as `window.Session`.
 *
 * Code is in English; there are no user-facing strings here.
 */

const Session = {
  STORAGE_KEY: 'dls.session',

  _read() {
    try {
      const raw = window.localStorage.getItem(this.STORAGE_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch (err) {
      return {};
    }
  },

  _write(data) {
    window.localStorage.setItem(this.STORAGE_KEY, JSON.stringify(data));
  },

  /** Access token (JWT) or null. */
  getToken() {
    return this._read().accessToken || null;
  },

  /** Refresh token or null. */
  getRefreshToken() {
    return this._read().refreshToken || null;
  },

  /** Logged-in user object (e.g. { email, username }) or null. */
  getUser() {
    return this._read().user || null;
  },

  /** True when an access token is present. */
  isAuthenticated() {
    return Boolean(this.getToken());
  },

  /** Persist a new session after login. */
  setSession(accessToken, refreshToken, user) {
    this._write({
      accessToken: accessToken,
      refreshToken: refreshToken || null,
      user: user || null,
    });
  },

  /** Clear the session (logout). */
  clear() {
    window.localStorage.removeItem(this.STORAGE_KEY);
  },
};

window.Session = Session;
