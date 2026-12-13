/* Admin dashboard logic */
const adminUser = requireLogin("admin");
if (adminUser) {
  document.getElementById("welcome").textContent = `Admin: ${adminUser.name}`;
  loadAdminCourses();
  loadStudents();
  loadAllRegistrations();
}

document.getElementById("courseForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("courseMsg");
  try {
    await api("/admin/courses", {
      method: "POST",
      body: {
        course_code: document.getElementById("c_code").value.trim(),
        title: document.getElementById("c_title").value.trim(),
        credit_hours: Number(document.getElementById("c_credits").value),
        max_seats: Number(document.getElementById("c_seats").value),
        semester: document.getElementById("c_semester").value.trim(),
      },
    });
    msg.textContent = "Course created";
    msg.style.color = "#27ae60";
    e.target.reset();
    loadAdminCourses();
  } catch (err) {
    msg.textContent = err.message;
    msg.style.color = "#c0392b";
  }
});

async function loadAdminCourses() {
  const courses = await api("/courses");
  const tbody = document.querySelector("#adminCourseTable tbody");
  tbody.innerHTML = "";
  courses.forEach((c) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${c.course_code}</td><td>${c.title}</td><td>${c.credit_hours}</td>
      <td>${c.enrolled}/${c.max_seats}</td><td>${c.semester}</td>
      <td><button class="btn small danger" onclick="deleteCourse(${c.id})">Delete</button></td>`;
    tbody.appendChild(tr);
  });
}

async function deleteCourse(id) {
  if (!confirm("Delete this course?")) return;
  try {
    await api(`/admin/courses/${id}`, { method: "DELETE" });
    loadAdminCourses();
  } catch (err) {
    alert(err.message);
  }
}

async function loadStudents() {
  const students = await api("/admin/students");
  const tbody = document.querySelector("#studentTable tbody");
  tbody.innerHTML = "";
  students.forEach((s) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${s.full_name}</td><td>${s.email}</td><td>${s.student_regno || "-"}</td>`;
    tbody.appendChild(tr);
  });
}

async function loadAllRegistrations() {
  const regs = await api("/admin/registrations");
  const tbody = document.querySelector("#allRegTable tbody");
  tbody.innerHTML = "";
  regs.forEach((r) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${r.full_name} (${r.email})</td>
      <td>${r.course_code} - ${r.title}</td><td>${r.status}</td>
      <td>${new Date(r.registered_at).toLocaleString()}</td>`;
    tbody.appendChild(tr);
  });
}
