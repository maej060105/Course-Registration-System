import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api, storeSession } from "../../api/client";
import { useAuth } from "./AuthContext";

export default function LoginForm() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const data = await api.post("/api/auth/login", { email, password }, false);
      storeSession(data.token, data.user);
      login(data.user);
      const target = location.state?.from?.pathname;
      navigate(target || (data.user.role === "admin" ? "/admin" : "/"));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-card">
      <h2>Sign in</h2>
      <p className="muted">Students and administrators use the same login.</p>
      {error && <div className="alert error">{error}</div>}
      <form onSubmit={submit}>
        <label htmlFor="login-email">Email</label>
        <input
          id="login-email"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="you@university.edu"
          required
        />
        <label htmlFor="login-password">Password</label>
        <input
          id="login-password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Your password"
          required
        />
        <button type="submit" disabled={busy}>
          {busy ? "Signing in..." : "Sign in"}
        </button>
      </form>
      <p className="muted">
        No account yet? <Link to="/register">Register as a student</Link>
      </p>
    </div>
  );
}
