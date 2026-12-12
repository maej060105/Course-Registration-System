import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export default function Navbar() {
  const { user, logout } = useAuth();
  if (!user) return null;

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link to="/" className="brand">
          Course Registration System
        </Link>
        <nav>
          <Link to="/">Dashboard</Link>
          {user.role === "admin" && <Link to="/admin">Admin panel</Link>}
        </nav>
        <div className="navbar-user">
          <span className="badge">{user.role}</span>
          <span>{user.full_name}</span>
          <button className="link-btn" onClick={logout}>
            Logout
          </button>
        </div>
      </div>
    </header>
  );
}
