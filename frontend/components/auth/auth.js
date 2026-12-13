/* Shared auth component logic: guards pages by role. */
function requireLogin(role = null) {
  const token = localStorage.getItem("token");
  const userRole = localStorage.getItem("role");
  if (!token) {
    window.location.href = "/login.html";
    return null;
  }
  if (role && userRole !== role) {
    window.location.href = userRole === "admin" ? "/admin.html" : "/student.html";
    return null;
  }
  return { role: userRole, name: localStorage.getItem("name") };
}

function logout() {
  localStorage.clear();
  window.location.href = "/login.html";
}
