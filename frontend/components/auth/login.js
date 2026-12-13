/* Login page component logic */
document.getElementById("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("loginMsg");
  msg.textContent = "";

  try {
    const data = await api("/auth/login", {
      method: "POST",
      body: {
        tenant_id: document.getElementById("tenant").value,
        email: document.getElementById("email").value.trim(),
        password: document.getElementById("password").value,
      },
    });
    saveSession(data);
    window.location.href = data.role === "admin" ? "/admin.html" : "/student.html";
  } catch (err) {
    msg.textContent = err.message;
    msg.style.color = "#c0392b";
  }
});

// Load university list into the tenant dropdown
(async () => {
  try {
    const tenants = await api("/auth/tenants");
    const select = document.getElementById("tenant");
    tenants.forEach((t) => {
      const opt = document.createElement("option");
      opt.value = t.id;
      opt.textContent = t.name;
      select.appendChild(opt);
    });
  } catch (err) {
    console.error("Could not load universities", err);
  }
})();
