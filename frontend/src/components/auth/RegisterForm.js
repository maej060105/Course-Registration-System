import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, storeSession } from "../../api/client";
import { useAuth } from "./AuthContext";

export default function RegisterForm() {
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    student_number: "",
    tenant_id: "",
  });
  const [tenants, setTenants] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    api
      .get("/api/tenants", false)
      .then((data) => setTenants(data.tenants))
      .catch((err) => setError(err.message));
  }, []);

  const update = (field) => (event) =>
    setForm((prev) => ({ ...prev, [field]: event.target.value }));

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const payload = {
        ...form,
        tenant_id: form.tenant_id ? Number(form.tenant_id) : null,
      };
      const data = await api.post("/api/auth/register", payload, false);
      storeSession(data.token, data.user);
      login(data.user);
      navigate("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-card">
      <h2>Create a student account</h2>
      <p className="muted">Pick the school (tenant) you belong to.</p>
      {error && <div className="alert error">{error}</div>}
      <form onSubmit={submit}>
        <label htmlFor="reg-name">Full name</label>
        <input id="reg-name" value={form.full_name} onChange={update("full_name")} required />

        <label htmlFor="reg-tenant">School / Department</label>
        <select id="reg-tenant" value={form.tenant_id} onChange={update("tenant_id")} required>
          <option value="" disabled>
            Select your school
          </option>
          {tenants.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name} ({t.code})
            </option>
          ))}
        </select>

        <label htmlFor="reg-student-number">Student number (optional)</label>
        <input
          id="reg-student-number"
          value={form.student_number}
          onChange={update("student_number")}
        />

        <label htmlFor="reg-email">Email</label>
        <input
          id="reg-email"
          type="email"
          value={form.email}
          onChange={update("email")}
          required
        />

        <label htmlFor="reg-password">Password (min 8 characters)</label>
        <input
          id="reg-password"
          type="password"
          minLength={8}
          value={form.password}
          onChange={update("password")}
          required
        />

        <button type="submit" disabled={busy}>
          {busy ? "Creating account..." : "Register"}
        </button>
      </form>
      <p className="muted">
        Already registered? <Link to="/login">Sign in</Link>
      </p>
    </div>
  );
}
