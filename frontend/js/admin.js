/* admin.js - admin dashboard behaviour. All data comes from the
   Python controller API; nothing here talks to the database. */

(() => {
  const state = { departments: [], courses: [] };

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

  /* ---------------- shared loaders ---------------- */
  const loadStats = async () => {
    const stats = await API.get("/api/admin/stats");
    document.getElementById("stats-row").innerHTML = [
      ["Courses", stats.courses], ["Departments", stats.departments],
      ["Students", stats.students], ["Registrations", stats.registrations],
    ].map(([label, value]) => `
      <div class="stat-card"><span class="stat-value">${value}</span>
      <span class="stat-label">${label}</span></div>`).join("");
  };

  const loadDepartments = async () => {
    const { departments } = await API.get("/api/admin/departments");
    state.departments = departments;
    document.querySelector("#departments-table tbody").innerHTML =
      departments.map((dept) => `<tr>
        <td><strong>${escape(dept.code)}</strong></td>
        <td>${escape(dept.name)}</td>
        <td>${dept.course_count}</td>
        <td>${dept.student_count}</td>
        <td><button class="btn small danger" data-del-dept="${dept.id}">Delete</button></td>
      </tr>`).join("");
    const options = departments
      .map((d) => `<option value="${d.id}">${escape(d.code)} — ${escape(d.name)}</option>`)
      .join("");
    document.getElementById("course-department").innerHTML = options;
    document.getElementById("student-department").innerHTML = options;
  };

  const loadCourses = async () => {
    const { courses } = await API.get("/api/admin/courses");
    state.courses = courses;
    document.querySelector("#admin-courses-table tbody").innerHTML =
      courses.map((course) => `<tr>
        <td><strong>${escape(course.code)}</strong></td>
        <td>${escape(course.title)}</td>
        <td>${escape(course.department_code)}</td>
        <td>${course.credit_hours}</td>
        <td>${escape(course.meeting_days)} ${escape(course.start_time)}-${escape(course.end_time)}</td>
        <td>${escape(course.instructor || "—")}</td>
        <td>${course.enrolled}/${course.capacity}</td>
        <td>
          <button class="btn small ghost" data-edit-course="${course.id}">Edit</button>
          <button class="btn small danger" data-del-course="${course.id}">Delete</button>
        </td>
      </tr>`).join("");
    const filter = document.getElementById("report-course-filter");
    const selected = filter.value;
    filter.innerHTML = `<option value="">All courses</option>` +
      courses.map((c) => `<option value="${c.id}">${escape(c.code)} — ${escape(c.title)}</option>`).join("");
    if (selected) filter.value = selected;
  };

  const loadStudents = async () => {
    const { students } = await API.get("/api/admin/students");
    document.querySelector("#students-table tbody").innerHTML =
      students.map((student) => `<tr>
        <td>${escape(student.full_name)}</td>
        <td>${escape(student.email)}</td>
        <td>${escape(student.department_code || "—")}</td>
        <td>${student.registration_count}</td>
        <td>${student.is_active ? '<span class="badge ok">Active</span>' : '<span class="badge danger">Disabled</span>'}</td>
        <td><button class="btn small danger" data-del-student="${student.id}">Delete</button></td>
      </tr>`).join("");
  };

  const loadReport = async () => {
    const courseId = document.getElementById("report-course-filter").value;
    const { registrations } = await API.get(
      "/api/admin/registrations" + (courseId ? `?course_id=${courseId}` : ""));
    document.querySelector("#report-table tbody").innerHTML =
      registrations.length
        ? registrations.map((row) => `<tr>
            <td><strong>${escape(row.course_code)}</strong> ${escape(row.course_title)}</td>
            <td>${escape(row.student_name)}</td>
            <td>${escape(row.student_email)}</td>
            <td>${escape(row.department_code)}</td>
            <td>${escape(row.registered_at)}</td>
          </tr>`).join("")
        : `<tr><td colspan="5" class="muted">No registrations found.</td></tr>`;
  };

  const refreshAll = async () => {
    clearError();
    try {
      await Promise.all([loadStats(), loadDepartments(), loadCourses(), loadStudents(), loadReport()]);
    } catch (error) {
      showError(error.message);
    }
  };

  /* ---------------- forms ---------------- */
  document.getElementById("department-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearError();
    try {
      await API.post("/api/admin/departments", {
        code: document.getElementById("department-code").value,
        name: document.getElementById("department-name").value,
      });
      event.target.reset();
      await refreshAll();
    } catch (error) { showError(error.message); }
  });

  document.getElementById("student-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearError();
    try {
      await API.post("/api/admin/students", {
        full_name: document.getElementById("student-name").value,
        email: document.getElementById("student-email").value,
        department_id: document.getElementById("student-department").value,
        password: document.getElementById("student-password").value,
      });
      event.target.reset();
      await refreshAll();
    } catch (error) { showError(error.message); }
  });

  const fillCourseForm = (course) => {
    document.getElementById("course-id").value = course ? course.id : "";
    document.getElementById("course-form-title").textContent = course ? `Edit ${course.code}` : "Add course";
    document.getElementById("course-code").value = course ? course.code : "";
    document.getElementById("course-title").value = course ? course.title : "";
    document.getElementById("course-department").value = course ? course.department_id : "";
    document.getElementById("course-credits").value = course ? course.credit_hours : 3;
    document.getElementById("course-capacity").value = course ? course.capacity : 30;
    document.getElementById("course-instructor").value = course ? (course.instructor || "") : "";
    document.getElementById("course-days").value = course ? course.meeting_days : "Mon,Wed";
    document.getElementById("course-start").value = course ? course.start_time : "09:00";
    document.getElementById("course-end").value = course ? course.end_time : "10:30";
  };

  document.getElementById("course-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    clearError();
    const payload = {
      code: document.getElementById("course-code").value,
      title: document.getElementById("course-title").value,
      department_id: document.getElementById("course-department").value,
      credit_hours: document.getElementById("course-credits").value,
      capacity: document.getElementById("course-capacity").value,
      instructor: document.getElementById("course-instructor").value,
      meeting_days: document.getElementById("course-days").value,
      start_time: document.getElementById("course-start").value,
      end_time: document.getElementById("course-end").value,
    };
    const courseId = document.getElementById("course-id").value;
    try {
      if (courseId) {
        await API.put(`/api/admin/courses/${courseId}`, payload);
      } else {
        await API.post("/api/admin/courses", payload);
      }
      fillCourseForm(null);
      await refreshAll();
    } catch (error) { showError(error.message); }
  });

  document.getElementById("course-form-reset").addEventListener("click", () => fillCourseForm(null));

  document.getElementById("report-course-filter").addEventListener("change", () => {
    clearError();
    loadReport().catch((error) => showError(error.message));
  });

  /* ---------------- row actions ---------------- */
  document.addEventListener("click", async (event) => {
    const target = event.target.dataset;
    if (!target || (!target.delDept && !target.delCourse && !target.delStudent && !target.editCourse)) return;
    clearError();
    try {
      if (target.delDept && confirm("Delete this department?")) {
        await API.del(`/api/admin/departments/${target.delDept}`);
      } else if (target.delCourse && confirm("Delete this course?")) {
        await API.del(`/api/admin/courses/${target.delCourse}`);
      } else if (target.delStudent && confirm("Delete this student and their registrations?")) {
        await API.del(`/api/admin/students/${target.delStudent}`);
      } else if (target.editCourse) {
        const course = state.courses.find((c) => String(c.id) === String(target.editCourse));
        if (course) { fillCourseForm(course); activateTab("courses"); }
        return;
      }
      await refreshAll();
    } catch (error) { showError(error.message); }
  });

  /* ---------------- boot ---------------- */
  (async () => {
    const user = await AuthGuard.require("admin");
    if (!user) return;
    document.getElementById("user-chip").textContent =
      `${user.full_name} · ${user.institution_name}`;
    AuthGuard.mountHeader("admin");
    activateTab("courses");
    refreshAll();
  })();
})();
