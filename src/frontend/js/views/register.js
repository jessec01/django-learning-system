'use strict';

/**
 * View logic for register.html (exclusive to this template).
 *
 * Handles client-side validation (mirroring the backend domain value-object
 * rules) and submits the registration through the shared Api contract
 * (js/core/api.js). Communication with global UI goes through AppBus.
 *
 * Code is in English; user-facing strings are in Spanish.
 */

(function () {
  const form = document.getElementById('register-form');
  if (!form) return;

  const submitBtn = document.getElementById('submit-btn');

  /* ------------------------------------------------------------------
   * Validation — mirrors backend domain rules (value objects)
   * ------------------------------------------------------------------ */

  function textError(displayName, value, min, max) {
    if (typeof value !== 'string' || value.length === 0) {
      return displayName + ' es obligatorio.';
    }
    if (value.trim() !== value) {
      return displayName + ' no debe tener espacios al inicio o al final.';
    }
    if (value.length < min) {
      return displayName + ' debe tener al menos ' + min + ' caracteres.';
    }
    if (value.length > max) {
      return displayName + ' debe tener como máximo ' + max + ' caracteres.';
    }
    return null;
  }

  function validateFirstName(value) {
    return textError('El nombre', value, 2, 50);
  }

  function validateLastName(value) {
    return textError('El apellido', value, 2, 50);
  }

  function validateUsername(value) {
    return textError('El nombre de usuario', value, 2, 50);
  }

  function validateEmail(value) {
    const base = textError('El correo electrónico', value, 2, 50);
    if (base) return base;
    // Client-only format check (the backend only validates length/whitespace).
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
      return 'El correo electrónico no tiene un formato válido.';
    }
    return null;
  }

  function validatePhone(value) {
    if (typeof value !== 'string' || value.length === 0) {
      return 'El teléfono es obligatorio.';
    }
    if (value.trim() !== value) {
      return 'El teléfono no debe tener espacios al inicio o al final.';
    }
    if (value.length !== 13) {
      return 'El teléfono debe tener exactamente 13 caracteres (incluye el código de país).';
    }
    return null;
  }

  function validatePassword(value) {
    return textError('La contraseña', value, 6, 25);
  }

  function validateConfirm(value, password) {
    if (typeof value !== 'string' || value.length === 0) {
      return 'Debes repetir la contraseña.';
    }
    if (value !== password) {
      return 'Las contraseñas no coinciden.';
    }
    return null;
  }

  const validators = {
    first_name: validateFirstName,
    last_name: validateLastName,
    username: validateUsername,
    email: validateEmail,
    phone: validatePhone,
    password: validatePassword,
  };

  /* ------------------------------------------------------------------
   * Helpers
   * ------------------------------------------------------------------ */

  function readValues() {
    const out = {};
    for (const name of Object.keys(validators)) {
      out[name] = form.elements[name].value;
    }
    return out;
  }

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

  function validateAll(values) {
    const errors = {};
    for (const name of Object.keys(validators)) {
      const err = validators[name](values[name]);
      if (err) errors[name] = err;
    }
    const confirmErr = validateConfirm(form.elements.confirm_password.value, values.password);
    if (confirmErr) errors.confirm_password = confirmErr;
    return errors;
  }

  function renderErrors(errors) {
    for (const [name, message] of Object.entries(errors)) {
      showError(name, message);
    }
  }

  function focusFirstError(errors) {
    const first = Object.keys(errors)[0];
    if (first && form.elements[first]) {
      form.elements[first].focus();
    }
  }

  function setLoading(loading) {
    submitBtn.disabled = loading;
    submitBtn.textContent = loading ? 'Creando cuenta…' : 'Crear cuenta';
  }

  // Map backend English messages (use cases) to Spanish UI.
  const SERVER_MESSAGES = {
    'Username already exists': 'El nombre de usuario ya existe.',
    'Email already exists': 'El correo electrónico ya está registrado.',
    'Invalid password': 'La contraseña no es válida.',
  };

  function handleApiError(error) {
    let message = 'No se pudo conectar con el servidor. Inténtalo de nuevo.';

    if (error && error.name === 'ApiError') {
      if (error.status === 0) {
        message = 'No se pudo conectar con el servidor. Inténtalo de nuevo.';
      } else if (error.status === 400) {
        message = 'Revisa los datos ingresados.';
      } else if (error.status === 409) {
        message = SERVER_MESSAGES[error.message] || 'Los datos ya están registrados.';
      } else if (error.status >= 500) {
        message = 'Error interno del servidor. Inténtalo más tarde.';
      } else if (error.message) {
        message = SERVER_MESSAGES[error.message] || error.message;
      }
    }

    AppBus.emit(Events.NOTIFY, { type: 'error', message });
  }

  /* ------------------------------------------------------------------
   * Submit
   * ------------------------------------------------------------------ */

  async function handleSubmit(event) {
    event.preventDefault();
    clearErrors();

    const values = readValues();
    const errors = validateAll(values);
    if (Object.keys(errors).length > 0) {
      renderErrors(errors);
      focusFirstError(errors);
      return;
    }

    // confirm_password is a UI-only field and is never sent to the backend.
    const payload = {
      first_name: values.first_name,
      last_name: values.last_name,
      username: values.username,
      email: values.email,
      password: values.password,
      phone: values.phone,
    };

    setLoading(true);
    try {
      await Api.register(payload);
      AppBus.emit(Events.NOTIFY, {
        type: 'success',
        message: 'Cuenta creada correctamente. Redirigiendo…',
      });
      form.reset();
      window.setTimeout(function () {
        window.location.replace('login.html');
      }, 1200);
    } catch (error) {
      handleApiError(error);
    } finally {
      setLoading(false);
    }
  }

  /* ------------------------------------------------------------------
   * Password visibility toggle
   * ------------------------------------------------------------------ */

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

  /* ------------------------------------------------------------------
   * Boot
   * ------------------------------------------------------------------ */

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
