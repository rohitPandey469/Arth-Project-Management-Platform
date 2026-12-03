import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { errorMessage } from "../api";

const links = [
  { to: "/", label: "Overview", end: true },
  { to: "/projects", label: "Projects" },
  { to: "/tasks", label: "My tasks" },
];

export default function AppShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  async function handleLogout() {
    let logoutWarning = "";
    try {
      await logout();
    } catch (logoutError) {
      logoutWarning = errorMessage(logoutError);
    } finally {
      navigate("/login", {
        replace: true,
        state: logoutWarning ? { logoutWarning } : undefined,
      });
    }
  }

  return (
    <div className="app-frame">
      <header className="app-header">
        <div className="header-inner">
          <Link className="brand" to="/" aria-label="Arth home">ARTH</Link>
          <nav className="primary-nav" aria-label="Main navigation">
            {links.map((link) => (
              <NavLink key={link.to} to={link.to} end={link.end} className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>
                {link.label}
              </NavLink>
            ))}
          </nav>
          <div className="account-actions">
            <span className="account-name">{user?.name}</span>
            <button className="button button-secondary" onClick={handleLogout}>Sign out</button>
          </div>
        </div>
      </header>
      <main className="page-content"><Outlet /></main>
    </div>
  );
}
