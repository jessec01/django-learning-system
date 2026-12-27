'use strict';

/**
 * View logic for login.html (exclusive to this template).
 *
 * Validates the form and submits credentials through Api.login. On success it
 * stores the returned tokens + user in Session and redirects to the dashboard.
 *
 * Code is in English; user-facing strings are in Spanish.
 */

(function () {
  const form = document.getElementById('login-form');
  if (!form) return;

  const submitBtn = document.getElementById('submit-btn');

  function showError(fieldName, message) {
    const input = form.elements[fieldName];
    const errorEl = form.querySelector('[data-error-for="' + fieldName + '"]');
    if (input) {
      if (message) input.setAttribute('aria-invalid', 'true');
      else input.removeAttribute('aria-invalid');
    }
    if (errorEl) {
      errorEl.textContent = message || '';
      errorEl.hidden = !message;
    }
  }

  function clearErrors() {
    form.querySelectorAll('[data-error-for]').forEach(function (el) {
      el.textContent = '';
      el.hidden = true;
    });
    form.querySelectorAll('input[aria-invalid]').forEach(function (el) {
      el.removeAttribute('aria-invalid');
    });
  }

  function validate() {
    const email = form.elements.email.value.trim();
    const password = form.elements.password.value;
    let ok = true;

    if (!email) {
      showError('email', 'El correo electrónico es obligatorio.');
      ok = false;
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      showError('email', 'El correo electrónico no tiene un formato válido.');
      ok = false;
    }

    if (!password) {
      showError('password', 'La contraseña es obligatoria.');
      ok = false;
    }

    return ok;
  }

  function setLoading(loading) {
    submitBtn.disabled = loading;
    submitBtn.textContent = loading ? 'Ingresando…' : 'Iniciar sesión';
  }

  function handleApiError(error) {
    let message = 'No se pudo conectar con el servidor. Inténtalo de nuevo.';
    if (error && error.name === 'ApiError') {
      if (error.status === 401) {
        message = 'Correo o contraseña incorrectos.';
      } else if (error.status === 0) {
        message = 'No se pudo conectar con el servidor. Inténtalo de nuevo.';
      } else if (error.status >= 500) {
        message = 'Error interno del servidor. Inténtalo más tarde.';
      } else if (error.message) {
        message = error.message;
      }
    }
    AppBus.emit(Events.NOTIFY, { type: 'error', message });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    clearErrors();

    if (!validate()) return;

    setLoading(true);
    try {
      const result = await Api.login({
        email: form.elements.email.value.trim(),
        password: form.elements.password.value,
      });
      window.Session.setSession(result.access, result.refresh, {
        email: result.user.email,
        username: result.user.username,
        role: result.user.role,
      });
      window.location.replace('index.html');
    } catch (error) {
      handleApiError(error);
    } finally {
      setLoading(false);
    }
  }

  function handleToggle(event) {
    const toggle = event.target.closest('[data-toggle]');
    if (!toggle) return;
    const input = document.getElementById(toggle.getAttribute('data-toggle'));
    if (!input) return;

    const willReveal = input.type === 'password';
    input.type = willReveal ? 'text' : 'password';
    toggle.setAttribute('aria-label', willReveal ? 'Ocultar contraseña' : 'Mostrar contraseña');
    toggle.setAttribute('aria-pressed', String(willReveal));
  }

  function boot() {
    form.addEventListener('submit', handleSubmit);
    form.addEventListener('click', handleToggle);
  }

  if (window.__APP_READY__) {
    boot();
  } else {
    AppBus.on(Events.APP_READY, boot);
  }
})();
