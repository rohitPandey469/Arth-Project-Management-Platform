import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";
import { errorMessage } from "../api";

export default function Login() {
  const { login } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(form.email, form.password);
      navigate("/", { replace: true });
    } catch (requestError) {
      setError(errorMessage(requestError));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-panel">
        <Link className="brand" to="/">ARTH</Link>
        <form className="auth-form" onSubmit={submit}>
          <div>
            <h1>Sign in</h1>
            <p className="muted">Use your email and password to continue.</p>
          </div>
          {location.state?.registered && <div className="success-alert" role="status">Account created. You can sign in now.</div>}
          {location.state?.logoutWarning && <div className="warning-alert" role="alert">Could not confirm server-side logout. The local session has been cleared. ({location.state.logoutWarning})</div>}
          {error && <div className="alert error-alert" role="alert">{error}</div>}
          <label>Email address<input type="email" autoComplete="email" required placeholder="you@company.com" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
          <label>Password<input type="password" autoComplete="current-password" required placeholder="Enter your password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></label>
          <button className="button button-primary button-full" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        </form>
        <p className="auth-switch">New to Arth? <Link to="/register">Create an account</Link></p>
      </section>
    </main>
  );
}
