/* Registration page component logic */
document.getElementById("registerForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("registerMsg");
  msg.textContent = "";

  try {
    const data = await api("/auth/register", {
      method: "POST",
      body: {
        tenant_id: Number(document.getElementById("tenant").value),
        full_name: document.getElementById("fullName").value.trim(),
        email: document.getElementById("email").value.trim(),
        student_regno: document.getElementById("regno").value.trim(),
        password: document.getElementById("password").value,
      },
    });
    saveSession(data);
    window.location.href = "/student.html";
  } catch (err) {
    msg.textContent = err.message;
    msg.style.color = "#c0392b";
  }
});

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
