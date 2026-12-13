/* auth-guard.js - authentication component (frontend/components/auth).
   Protects pages: verifies the server-side session and the role,
   redirects to the login page when not authenticated, and provides
   the shared header + logout behaviour. */

window.AuthGuard = {
  async require(role) {
    let user = null;
    try {
      const data = await API.get("/api/auth/me");
      user = data.user;
    } catch (error) {
      window.location.href = "/index.html";
      return null;
    }
    if (role && user.role !== role) {
      window.location.href = user.role === "admin" ? "/admin.html" : "/student.html";
      return null;
    }
    return user;
  },

  async logout() {
    try { await API.post("/api/auth/logout"); } catch (error) { /* ignore */ }
    window.location.href = "/index.html";
  },

  mountHeader(activePage) {
    const links = [
      { id: "courses", label: "Courses", href: "#" },
      { id: "registrations", label: "My Registrations", href: "#" },
    ];
    if (activePage === "admin") {
      links.push(
        { id: "departments", label: "Departments", href: "#" },
        { id: "students", label: "Students", href: "#" },
        { id: "reports", label: "Reports", href: "#" },
      );
    }
    const nav = document.getElementById("main-nav");
    if (nav) {
      nav.innerHTML = links
        .map((l) => `<button class="nav-link" data-tab="${l.id}">${l.label}</button>`)
        .join("");
    }
    const logoutBtn = document.getElementById("logout-btn");
    if (logoutBtn) logoutBtn.addEventListener("click", () => this.logout());
  },
};
