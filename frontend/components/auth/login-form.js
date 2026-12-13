/* login-form.js - login component (frontend/components/auth).
   One login form for both end users (students) and admins. The user
   picks their institution (tenant), and the server decides the role;
   the form then forwards to the matching dashboard. */

(() => {
  const form = document.getElementById("login-form");
  if (!form) return;

  const institutionSelect = document.getElementById("institution");
  const emailInput = document.getElementById("email");
  const passwordInput = document.getElementById("password");
  const errorBox = document.getElementById("login-error");
  const submitBtn = document.getElementById("login-submit");

  const showError = (message) => {
    errorBox.textContent = message;
    errorBox.hidden = false;
  };

  const redirectFor = (user) => {
    window.location.href = user.role === "admin" ? "/admin.html" : "/student.html";
  };

  /* If a session already exists, skip the form */
  API.get("/api/auth/me")
    .then((data) => redirectFor(data.user))
    .catch(() => {});

  /* Load the tenant list for the institution dropdown */
  API.get("/api/institutions")
    .then((data) => {
      institutionSelect.innerHTML =
        '<option value="" disabled selected>Select your institution</option>' +
        data.institutions
          .map((i) => `<option value="${i.code}">${i.name} (${i.code})</option>`)
          .join("");
    })
    .catch(() => showError("Could not reach the server. Is the backend running?"));

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    errorBox.hidden = true;
    submitBtn.disabled = true;
    submitBtn.textContent = "Signing in...";
    try {
      const data = await API.post("/api/auth/login", {
        institution_code: institutionSelect.value,
        email: emailInput.value.trim(),
        password: passwordInput.value,
      });
      redirectFor(data.user);
    } catch (error) {
      showError(error.message);
      submitBtn.disabled = false;
      submitBtn.textContent = "Sign in";
    }
  });
})();
