/* Student dashboard logic */
const user = requireLogin("student");
if (user) {
  document.getElementById("welcome").textContent = `Student: ${user.name}`;
  loadCourses();
  loadMyRegistrations();
}

async function loadCourses() {
  const courses = await api("/courses");
  const tbody = document.querySelector("#courseTable tbody");
  tbody.innerHTML = "";
  courses.forEach((c) => {
    const tr = document.createElement("tr");
    const full = c.enrolled >= c.max_seats;
    tr.innerHTML = `
      <td>${c.course_code}</td><td>${c.title}</td><td>${c.credit_hours}</td>
      <td>${c.enrolled}/${c.max_seats}${full ? " (FULL)" : ""}</td><td>${c.semester}</td>
      <td><button class="btn small" ${full ? "disabled" : ""} onclick="registerCourse(${c.id})">Register</button></td>`;
    tbody.appendChild(tr);
  });
}

async function registerCourse(courseId) {
  try {
    await api("/registrations", { method: "POST", body: { course_id: courseId } });
    loadCourses();
    loadMyRegistrations();
  } catch (err) {
    alert(err.message);
  }
}

async function loadMyRegistrations() {
  const regs = await api("/registrations");
  const tbody = document.querySelector("#regTable tbody");
  tbody.innerHTML = "";
  regs.forEach((r) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${r.course_code}</td><td>${r.title}</td><td>${r.credit_hours}</td>
      <td>${r.status}</td>
      <td>${r.status === "registered"
        ? `<button class="btn small danger" onclick="dropCourse(${r.id})">Drop</button>` : ""}</td>`;
    tbody.appendChild(tr);
  });
}

async function dropCourse(regId) {
  try {
    await api(`/registrations/${regId}`, { method: "DELETE" });
    loadCourses();
    loadMyRegistrations();
  } catch (err) {
    alert(err.message);
  }
}
