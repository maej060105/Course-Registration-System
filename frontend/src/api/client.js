const API_URL = process.env.REACT_APP_API_URL || "http://localhost:5000";
const TOKEN_KEY = "crs_token";
const USER_KEY = "crs_user";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser() {
  const raw = localStorage.getItem(USER_KEY);
  return raw ? JSON.parse(raw) : null;
}

export function storeSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function request(path, { method = "GET", body, auth = true } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (auth) {
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }
  const response = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = {};
  try {
    data = await response.json();
  } catch (err) {
    data = { message: `Unexpected server response (${response.status})` };
  }
  if (!response.ok) {
    if (response.status === 401) clearSession();
    throw new Error(data.message || `Request failed (${response.status})`);
  }
  return data;
}

export const api = {
  get: (path, auth = true) => request(path, { auth }),
  post: (path, body, auth = true) => request(path, { method: "POST", body, auth }),
  put: (path, body) => request(path, { method: "PUT", body }),
  del: (path) => request(path, { method: "DELETE" }),
  apiUrl: API_URL,
};
