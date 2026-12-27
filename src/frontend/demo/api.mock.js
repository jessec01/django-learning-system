'use strict';

/**
 * Demo mock adapter — visual testing without a backend.
 *
 * Replaces `window.ApiAdapter` so Api.* calls resolve against in-memory logic
 * instead of a real fetch(). Loaded only in demo mode (see js/core/app.js);
 * production templates never include this file.
 *
 * Deterministic scenarios (documented in demo/README.md).
 */

(function () {
  const LATENCY_MS = 500;

  const DEMO_PROFILE = {
    username: 'demo_user',
    first_name: 'Demo',
    last_name: 'User',
    email: 'demo@correo.com',
    phone: '+584241234567',
  };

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

  async function mockLogin(body) {
    await delay();

    if (body.email === 'error@correo.com') {
      return fail(500, 'INTERNAL', 'Internal server error');
    }
    if (body.email === 'bloqueado@correo.com') {
      return fail(401, 'INVALID_CREDENTIALS', 'Invalid credentials');
    }

    const username = (body.email || '').split('@')[0] || 'demo_user';
    return {
      email: body.email,
      username: username,
      access: 'demo.access.' + username,
      refresh: 'demo.refresh.' + username,
      token_type: 'Bearer',
    };
  }

  async function mockShowProfile() {
    await delay();
    // Mirror the backend DTOOutputShowProfile shape (no username).
    return {
      first_name: DEMO_PROFILE.first_name,
      last_name: DEMO_PROFILE.last_name,
      email: DEMO_PROFILE.email,
      phone: DEMO_PROFILE.phone,
    };
  }

  async function mockUpdateProfile(body) {
    await delay();

    if (body && body.username === 'admin') {
      return fail(409, 'USERNAME_TAKEN', 'Username already exists');
    }

    return {
      username: (body && body.username) || DEMO_PROFILE.username,
      first_name: (body && body.first_name) || DEMO_PROFILE.first_name,
      last_name: (body && body.last_name) || DEMO_PROFILE.last_name,
      email: (body && body.email) || DEMO_PROFILE.email,
      phone: (body && body.phone) || DEMO_PROFILE.phone,
    };
  }

  const mockAdapter = {
    async request(method, path, body) {
      if (method === 'POST' && path === '/auth/register') {
        return mockRegister(body || {});
      }
      if (method === 'POST' && path === '/auth/login') {
        return mockLogin(body || {});
      }
      if (method === 'GET' && path === '/profile') {
        return mockShowProfile();
      }
      if (method === 'PATCH' && path === '/profile') {
        return mockUpdateProfile(body || {});
      }
      fail(501, 'NOT_IMPLEMENTED', 'Not implemented in demo');
    },
  };

  window.ApiAdapter = mockAdapter;
})();
