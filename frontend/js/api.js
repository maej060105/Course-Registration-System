/* Central API layer. The frontend ONLY talks to the backend API, never to MySQL.
   Relative path works both locally (python app.py serves the frontend) and
   on PythonAnywhere (same-origin WSGI app). */
const API = "/api";

function getToken() {
  return localStorage.getItem("token");
}

function saveSession(data) {
  localStorage.setItem("token", data.token);
  localStorage.setItem("role", data.role);
  localStorage.setItem("name", data.name || "");
}

function clearSession() {
  localStorage.clear();
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = "Bearer " + token;

  const res = await fetch(API + path, {
    method: options.method || "GET",
    headers,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });

  const data = await res.json().catch(() => ({}));
  if (res.status === 401) {
    clearSession();
    window.location.href = "/login.html";
    throw new Error(data.error || "Session expired");
  }
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}
