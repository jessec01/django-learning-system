'use strict';

/**
 * Demo mock adapter — visual testing without a backend.
 *
 * Replaces `window.ApiAdapter` so Api.* calls resolve against in-memory logic
 * instead of a real fetch(). Loaded only via `?demo` (see js/core/app.js);
 * production templates never include this file.
 *
 * Deterministic scenarios (documented in demo/README.md):
 *   username = "admin"          -> 409 username already exists
 *   email    = "usado@correo.com" -> 409 email already exists
 *   username = "error"          -> 500 internal server error
 *   otherwise                   -> 201 created
 */

(function () {
  const LATENCY_MS = 600;

  function delay() {
    return new Promise(function (resolve) {
      window.setTimeout(resolve, LATENCY_MS);
    });
  }

  function fail(status, code, message) {
    const err = new Error(message);
    err.name = 'ApiError';
    err.status = status;
    err.code = code;
    throw err;
  }

  async function mockRegister(body) {
    await delay();

    if (body.username === 'admin') {
      return fail(409, 'USERNAME_TAKEN', 'Username already exists');
    }
    if (body.email === 'usado@correo.com') {
      return fail(409, 'EMAIL_TAKEN', 'Email already exists');
    }
    if (body.username === 'error') {
      return fail(500, 'INTERNAL', 'Internal server error');
    }

    // Mirror the backend DTOOutputRegisterPerson shape.
    return {
      username: body.username,
      email: body.email,
      first_name: body.first_name,
      last_name: body.last_name,
      phone: body.phone,
    };
  }

  const mockAdapter = {
    async request(method, path, body) {
      if (method === 'POST' && path === '/auth/register') {
        return mockRegister(body || {});
      }
      fail(501, 'NOT_IMPLEMENTED', 'Not implemented in demo');
    },
  };

  window.ApiAdapter = mockAdapter;
})();
