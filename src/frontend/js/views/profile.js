'use strict';

/**
 * View logic for profile.html (view + edit).
 *
 * Loads the profile via Api.showProfile, renders it, and lets the user edit it
 * (partial update: only changed fields are sent via Api.updateProfile).
 *
 * Code is in English; user-facing strings are in Spanish.
 */

(function () {
  const view = document.getElementById('profile-view');
  const editSection = document.getElementById('profile-edit');
  const formEl = document.getElementById('profile-form');
  const editBtn = document.getElementById('edit-btn');
  const cancelBtn = document.getElementById('cancel-btn');
  const saveBtn = document.getElementById('save-btn');
  if (!view || !formEl) return;

  let current = null; // { username, first_name, last_name, email, phone }

  function initials(name) {
    if (!name) return '?';
    const parts = String(name).trim().split(/\s+/).filter(Boolean);
    if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
    return parts[0].slice(0, 2).toUpperCase();
  }

  function setText(selector, text) {
    const el = document.querySelector(selector);
    if (el) el.textContent = text || '—';
  }

  function renderView(p) {
    current = p;
    setText('[data-field="username"]', p.username);
    setText('[data-field="first_name"]', p.first_name);
    setText('[data-field="last_name"]', p.last_name);
    setText('[data-field="email"]', p.email);
    setText('[data-field="phone"]', p.phone);
    const full = [p.first_name, p.last_name].filter(Boolean).join(' ');
    setText('[data-fullname]', full || p.username);
    setText('[data-avatar-big]', initials(full || p.username));
  }

  function fillForm(p) {
    formEl.elements.first_name.value = p.first_name || '';
    formEl.elements.last_name.value = p.last_name || '';
    formEl.elements.username.value = p.username || '';
    formEl.elements.email.value = p.email || '';
    formEl.elements.phone.value = p.phone || '';
  }

  function showForm() {
    fillForm(current || {});
    clearErrors();
    view.hidden = true;
    editSection.hidden = false;
  }

  function showView() {
    clearErrors();
    editSection.hidden = true;
    view.hidden = false;
  }

  function showError(fieldName, message) {
    const input = formEl.elements[fieldName];
    const errorEl = formEl.querySelector('[data-error-for="' + fieldName + '"]');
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
    formEl.querySelectorAll('[data-error-for]').forEach(function (el) {
      el.textContent = '';
      el.hidden = true;
    });
    formEl.querySelectorAll('input[aria-invalid]').forEach(function (el) {
      el.removeAttribute('aria-invalid');
    });
  }

  // --- Validation (mirrors the backend update-profile rules, partial) ---

  function textError(displayName, value, min, max) {
    if (value === '') return null; // empty -> field is not being changed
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

  function emailError(value) {
    if (value === '') return null;
    const base = textError('El correo electrónico', value, 2, 50);
    if (base) return base;
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
      return 'El correo electrónico no tiene un formato válido.';
    }
    return null;
  }

  function phoneError(value) {
    if (value === '') return null;
    if (value.trim() !== value) {
      return 'El teléfono no debe tener espacios al inicio o al final.';
    }
    if (value.length !== 13) {
      return 'El teléfono debe tener exactamente 13 caracteres (incluye el código de país).';
    }
    return null;
  }

  function collect() {
    const values = {
      username: formEl.elements.username.value,
      first_name: formEl.elements.first_name.value,
      last_name: formEl.elements.last_name.value,
      email: formEl.elements.email.value,
      phone: formEl.elements.phone.value,
    };
    const errors = {};
    const errs = {
      username: textError('El nombre de usuario', values.username, 2, 50),
      first_name: textError('El nombre', values.first_name, 2, 50),
      last_name: textError('El apellido', values.last_name, 2, 50),
      email: emailError(values.email),
      phone: phoneError(values.phone),
    };
    for (const [k, v] of Object.entries(errs)) {
      if (v) errors[k] = v;
    }
    return { values, errors };
  }

  function diff(values) {
    const patch = {};
    for (const key of Object.keys(values)) {
      const newVal = values[key];
      if (newVal !== '' && newVal !== (current ? current[key] : null)) {
        patch[key] = newVal;
      }
    }
    return patch;
  }

  function handleApiError(error) {
    let message = 'No se pudo actualizar el perfil. Inténtalo de nuevo.';
    if (error && error.name === 'ApiError') {
      if (error.status === 0) {
        message = 'No se pudo conectar con el servidor. Inténtalo de nuevo.';
      } else if (error.status === 409) {
        message = error.message || 'Ese nombre de usuario o correo ya está en uso.';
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

    const { values, errors } = collect();
    if (Object.keys(errors).length > 0) {
      for (const [name, message] of Object.entries(errors)) {
        showError(name, message);
      }
      return;
    }

    const patch = diff(values);
    if (Object.keys(patch).length === 0) {
      AppBus.emit(Events.NOTIFY, { type: 'info', message: 'No hay cambios que guardar.' });
      showView();
      return;
    }

    saveBtn.disabled = true;
    try {
      const updated = await Api.updateProfile(patch);
      // Preserve the username from the session when the DTO omits it.
      const user = window.Session.getUser();
      renderView({
        username: updated.username || (user ? user.username : ''),
        first_name: updated.first_name,
        last_name: updated.last_name,
        email: updated.email,
        phone: updated.phone,
      });
      if (updated.username) {
        window.Session.setSession(window.Session.getToken(), window.Session.getRefreshToken(), {
          email: updated.email,
          username: updated.username,
        });
      }
      showView();
      AppBus.emit(Events.NOTIFY, { type: 'success', message: 'Perfil actualizado correctamente.' });
    } catch (error) {
      handleApiError(error);
    } finally {
      saveBtn.disabled = false;
    }
  }

  async function load() {
    try {
      const profile = await Api.showProfile();
      const user = window.Session.getUser();
      renderView({
        username: user ? user.username : '',
        first_name: profile.first_name,
        last_name: profile.last_name,
        email: profile.email,
        phone: profile.phone,
      });
    } catch (error) {
      AppBus.emit(Events.NOTIFY, { type: 'error', message: 'No se pudo cargar el perfil.' });
    }
  }

  function boot() {
    editBtn.addEventListener('click', showForm);
    cancelBtn.addEventListener('click', showView);
    formEl.addEventListener('submit', handleSubmit);
    load();
  }

  if (window.__APP_READY__) {
    boot();
  } else {
    AppBus.on(Events.APP_READY, boot);
  }
})();
