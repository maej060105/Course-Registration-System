/* student.js - student dashboard behaviour. All data comes from the
   Python controller API; nothing here talks to the database. */

(() => {
  let currentUser = null;

  const errorBox = document.getElementById("page-error");
  const showError = (message) => {
    errorBox.textContent = message;
    errorBox.hidden = false;
  };
  const clearError = () => { errorBox.hidden = true; };

  const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));

  /* ---------------- tabs ---------------- */
  const activateTab = (name) => {
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.hidden = panel.id !== `tab-${name}`;
    });
    document.querySelectorAll(".nav-link").forEach((link) => {
      link.classList.toggle("active", link.dataset.tab === name);
    });
  };
  document.getElementById("main-nav").addEventListener("click", (event) => {
    const tab = event.target.dataset && event.target.dataset.tab;
    if (tab) activateTab(tab);
  });

  /* ---------------- courses ---------------- */
  const loadCourses = async () => {
    const { courses } = await API.get("/api/courses");
    const tbody = document.querySelector("#courses-table tbody");
    tbody.innerHTML = courses.map((course) => {
      const seatsLeft = course.capacity - course.enrolled;
      const full = seatsLeft <= 0;
      const button = course.registered
        ? `<button class="btn small ghost" data-drop="${course.id}">Drop</button>`
        : (full
          ? `<span class="badge danger">Full</span>`
          : `<button class="btn small" data-register="${course.id}">Register</button>`);
      return `<tr>
        <td><strong>${escape(course.code)}</strong></td>
        <td>${escape(course.title)}</td>
        <td>${escape(course.department_code)}</td>
        <td>${course.credit_hours}</td>
        <td>${escape(course.meeting_days)} ${escape(course.start_time)}-${escape(course.end_time)}</td>
        <td>${escape(course.instructor || "—")}</td>
        <td>${course.enrolled}/${course.capacity}${full ? "" : ` (${seatsLeft} left)`}</td>
        <td>${button}</td>
      </tr>`;
    }).join("");
  };

  /* ---------------- registrations ---------------- */
  const loadRegistrations = async () => {
    const data = await API.get("/api/registrations");
    document.getElementById("credit-summary").textContent =
      `Total credits: ${data.total_credits} / ${data.max_credit_hours}`;
    const tbody = document.querySelector("#registrations-table tbody");
    tbody.innerHTML = data.registrations.length
      ? data.registrations.map((reg) => `<tr>
          <td><strong>${escape(reg.code)}</strong></td>
          <td>${escape(reg.title)}</td>
          <td>${escape(reg.department_code)}</td>
          <td>${reg.credit_hours}</td>
          <td>${escape(reg.meeting_days)} ${escape(reg.start_time)}-${escape(reg.end_time)}</td>
          <td>${escape(reg.registered_at)}</td>
          <td><button class="btn small ghost" data-drop="${reg.course_id}">Drop</button></td>
        </tr>`).join("")
      : `<tr><td colspan="7" class="muted">No registrations yet. Pick courses from the Courses tab.</td></tr>`;
  };

  const refreshAll = async () => {
    clearError();
    try {
      await Promise.all([loadCourses(), loadRegistrations()]);
    } catch (error) {
      showError(error.message);
    }
  };

  document.addEventListener("click", async (event) => {
    const registerId = event.target.dataset && event.target.dataset.register;
    const dropId = event.target.dataset && event.target.dataset.drop;
    if (!registerId && !dropId) return;
    clearError();
    try {
      const result = registerId
        ? await API.post(`/api/registrations/${registerId}`)
        : await API.del(`/api/registrations/${dropId}`);
      await refreshAll();
    } catch (error) {
      showError(error.message);
    }
  });

  /* ---------------- boot ---------------- */
  (async () => {
    currentUser = await AuthGuard.require("student");
    if (!currentUser) return;
    document.getElementById("user-chip").textContent =
      `${currentUser.full_name} · ${currentUser.institution_name}`;
    AuthGuard.mountHeader("student");
    activateTab("courses");
    refreshAll();
  })();
})();
