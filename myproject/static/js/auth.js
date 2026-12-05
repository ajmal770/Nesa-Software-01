document.addEventListener('DOMContentLoaded', function () {
  // Login password visibility toggle
  const loginToggleBtn = document.getElementById('togglePassword');
  const loginToggleIcon = document.getElementById('togglePasswordIcon');
  const loginPasswordInput = document.getElementById('id_password');

  if (loginToggleBtn && loginPasswordInput && loginToggleIcon) {
    loginToggleBtn.addEventListener('click', function () {
      const isHidden = loginPasswordInput.getAttribute('type') === 'password';
      loginPasswordInput.setAttribute('type', isHidden ? 'text' : 'password');
      loginToggleIcon.classList.toggle('bi-eye', !isHidden);
      loginToggleIcon.classList.toggle('bi-eye-slash', isHidden);
      loginToggleBtn.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
      loginToggleBtn.setAttribute('aria-pressed', isHidden ? 'true' : 'false');
    });
  }

  // Signup multi-field password visibility toggles
  document.querySelectorAll('.password-toggle').forEach(function (toggle) {
    toggle.addEventListener('click', function () {
      const targetId = this.getAttribute('data-target');
      const input = document.getElementById(targetId);
      const icon = this.querySelector('i');
      if (!input) return;
      const isHidden = input.getAttribute('type') === 'password';
      input.setAttribute('type', isHidden ? 'text' : 'password');
      if (icon) {
        icon.classList.toggle('bi-eye', !isHidden);
        icon.classList.toggle('bi-eye-slash', isHidden);
      }
    });
  });

  // Login submit button loading state
  const loginForm = document.getElementById('loginForm');
  const loginSubmitBtn = document.getElementById('loginSubmitBtn');

  if (loginForm && loginSubmitBtn) {
    loginForm.addEventListener('submit', function () {
      if (!loginForm.checkValidity()) {
        return;
      }
      loginSubmitBtn.disabled = true;
      loginSubmitBtn.innerHTML =
        '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span><span>Signing In...</span>';
    });
  }

  // Signup submit button loading state
  const signupForm = document.getElementById('signupForm');
  const signupBtn = document.getElementById('signupBtn');

  if (signupForm && signupBtn) {
    signupForm.addEventListener('submit', function () {
      signupBtn.disabled = true;
      signupBtn.innerHTML =
        '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span><span>Creating Account...</span>';
    });
  }

  // Re-enable submit buttons if user navigates back via bfcache
  window.addEventListener('pageshow', function (event) {
    if (event.persisted && loginSubmitBtn) {
      loginSubmitBtn.disabled = false;
      loginSubmitBtn.innerHTML = '<span>Sign In</span><i class="bi bi-arrow-right"></i>';
    }
    if (event.persisted && signupBtn) {
      signupBtn.disabled = false;
      signupBtn.innerHTML = '<span>Create Account</span><i class="bi bi-arrow-right"></i>';
    }
  });
});
