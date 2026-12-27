'use strict';

/**
 * Single Fetch API contract.
 *
 * All network traffic flows through this file. The default adapter is a real
 * fetch() transport; a demo adapter can replace it by assigning
 * `window.ApiAdapter` before the first request (see demo/api.mock.js).
 *
 * - Base URL: `window.API_BASE_URL` (default "/api/v1").
 * - Auth: attaches `Authorization: Bearer <token>` from `window.Session`.
 * - On HTTP 401 it emits `Events.AUTH_EXPIRED` so app.js can redirect to login.
 */

const DEFAULT_BASE_URL = '/api/v1';

/**
 * Standardized error thrown by the Api contract.
 * `status` is the HTTP status code, or 0 for a network/transport failure.
 */
class ApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code || null;
  }
}

function authToken() {
  return window.Session ? window.Session.getToken() : null;
}

function notifyAuthExpired() {
  if (window.AppBus && window.Events) {
    window.AppBus.emit(window.Events.AUTH_EXPIRED);
  }
}

/**
 * Real HTTP transport. Implementations follow a minimal signature:
 *     request(method, path, body) -> Promise<data>
 * and throw ApiError on failure.
 */
const fetchAdapter = {
  async request(method, path, body) {
    const base = window.API_BASE_URL || DEFAULT_BASE_URL;
    const url = base + path;

    const options = {
      method,
      headers: {
        Accept: 'application/json',
      },
    };

    const token = authToken();
    if (token) {
      options.headers.Authorization = 'Bearer ' + token;
    }

    if (body !== undefined) {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(body);
    }

    let response;
    try {
      response = await fetch(url, options);
    } catch (err) {
      throw new ApiError(0, 'NETWORK', 'Network error');
    }

    if (response.status === 401) {
      notifyAuthExpired();
    }

    let data = null;
    const text = await response.text();
    if (text) {
      try {
        data = JSON.parse(text);
      } catch (err) {
        data = text;
      }
    }

    if (!response.ok) {
      const message =
        (data && typeof data === 'object' && (data.message || data.error || data.detail)) ||
        (typeof data === 'string' ? data : null) ||
        `HTTP ${response.status}`;
      const code = data && typeof data === 'object' ? data.code || null : null;
      throw new ApiError(response.status, code, message);
    }

    return data;
  },
};

function currentAdapter() {
  return window.ApiAdapter || fetchAdapter;
}

/**
 * Public contract. Each method maps one backend use case to a route.
 * Routes are prepared for the future backend presentation layer.
 */
const Api = {
  /** Register a new user. Returns the created profile. */
  register(person) {
    return currentAdapter().request('POST', '/auth/register', person);
  },

  /** Log in. Returns { email, username, access, refresh, token_type }. */
  login(credentials) {
    return currentAdapter().request('POST', '/auth/login', credentials);
  },

  /** Fetch the authenticated user's profile. */
  showProfile() {
    return currentAdapter().request('GET', '/profile');
  },

  /** Partially update the authenticated user's profile. */
  updateProfile(patch) {
    return currentAdapter().request('PATCH', '/profile', patch);
  },
};

window.Api = Api;
window.ApiError = ApiError;
