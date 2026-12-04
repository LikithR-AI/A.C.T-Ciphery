import { useState } from "react";
import { DEMO_ACCOUNTS, saveBackendSession, saveDemoSession, type Role, type Session } from "../lib/auth";
import { loginBackend } from "../lib/api";
import { Icon } from "../components/ui";

export function Login({ onLogin }: { onLogin: (session: Session) => void }) {
  const [values, setValues] = useState({
    consumer: { user: DEMO_ACCOUNTS.consumer.user, pass: DEMO_ACCOUNTS.consumer.pass },
    admin: { user: DEMO_ACCOUNTS.admin.user, pass: DEMO_ACCOUNTS.admin.pass },
  });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<Role | null>(null);
  const [backendValues, setBackendValues] = useState({ user: "tester", pass: "test-password-123" });
  const [backendBusy, setBackendBusy] = useState(false);
  const [backendError, setBackendError] = useState<string | null>(null);

  const submit = async (role: Role, e: React.FormEvent) => {
    e.preventDefault();
    const entered = values[role];
    const expected = DEMO_ACCOUNTS[role];
    setBusy(role);
    setError(null);
    try {
      const backend = await loginBackend(entered.user.trim(), entered.pass);
      onLogin(saveBackendSession(backend.user.username, backend.user.role, backend.access_token));
      return;
    } catch {
      if (entered.user.trim() === expected.user && entered.pass === expected.pass) {
        onLogin(saveDemoSession(role));
        return;
      }
      setError("Backend login failed, and these credentials do not match the local demo account.");
    } finally {
      setBusy(null);
    }
  };

  const update = (role: Role, key: "user" | "pass", value: string) => {
    setValues((prev) => ({ ...prev, [role]: { ...prev[role], [key]: value } }));
  };

  const submitBackend = async (event: React.FormEvent) => {
    event.preventDefault();
    setBackendBusy(true);
    setBackendError(null);
    try {
      const backend = await loginBackend(backendValues.user.trim(), backendValues.pass);
      onLogin(saveBackendSession(backend.user.username, backend.user.role, backend.access_token));
    } catch (err) {
      setBackendError(err instanceof Error ? err.message : String(err));
    } finally {
      setBackendBusy(false);
    }
  };

  return (
    <div className="auth">
      <div className="auth-card">
        <div className="auth-intro">
          <div className="brand" style={{ padding: 0 }}>
            <div className="brand-mark">ACT</div>
            <div>
              <div className="brand-name">A.C.T Ciphery</div>
              <div className="brand-sub">Explainable AI · Cyber Defense</div>
            </div>
          </div>
          <div className="eyebrow" style={{ marginTop: 26 }}>Access control</div>
          <h1>Choose how you enter the workspace</h1>
          <p>
            Consumers verify suspicious links and UPI payments. Administrators also manage the bank
            transaction database, and every change they make is visible to consumers instantly.
          </p>
          <div className="auth-facts">
            <span className="chip chip-cyan">Two roles</span>
            <span className="chip">Local demo session</span>
            <span className="chip">Admin tools gated</span>
          </div>
          <p className="tiny muted" style={{ marginTop: 14, lineHeight: 1.6 }}>
            Backend mode: enter your FastAPI account, for example <span className="mono">tester</span> / <span className="mono">test-password-123</span> in this workspace. The demo accounts below are used only when backend login is unavailable.
          </p>
        </div>

        <div className="auth-options">
          <form className="auth-option auth-backend-option" onSubmit={(event) => void submitBackend(event)}>
            <div className="auth-option-head">
              <span className="auth-icon"><Icon name="spark" size={18} /></span>
              <div>
                <h2>Backend API login</h2>
                <p>Connect to JWT authentication and the 8 registered ML models.</p>
              </div>
            </div>
            <div className="auth-backend-fields">
              <div className="field"><span>Backend username</span><input className="input" value={backendValues.user} onChange={(event) => setBackendValues({ ...backendValues, user: event.target.value })} autoComplete="username" /></div>
              <div className="field"><span>Backend password</span><input className="input" type="password" value={backendValues.pass} onChange={(event) => setBackendValues({ ...backendValues, pass: event.target.value })} autoComplete="current-password" /></div>
            </div>
            <button className="btn btn-primary" type="submit" disabled={backendBusy || busy !== null}>
              <Icon name="spark" size={14} /> {backendBusy ? "Connecting…" : "Sign in to backend"}
            </button>
            <div className="auth-hint">Workspace account: tester / test-password-123</div>
            {backendError && <div className="auth-error">Backend login failed: {backendError}</div>}
          </form>

          <form className="auth-option" onSubmit={(e) => submit("consumer", e)}>
            <div className="auth-option-head">
              <span className="auth-icon"><Icon name="shield" size={18} /></span>
              <div>
                <h2>Consumer login</h2>
                <p>Scan links, verify payments and review evidence.</p>
              </div>
            </div>
            <div className="field"><span>Username</span>
              <input className="input" value={values.consumer.user} onChange={(e) => update("consumer", "user", e.target.value)} autoComplete="username" />
            </div>
            <div className="field"><span>Password</span>
              <input className="input" type="password" value={values.consumer.pass} onChange={(e) => update("consumer", "pass", e.target.value)} autoComplete="current-password" />
            </div>
            <button className="btn btn-primary" type="submit" style={{ width: "100%" }} disabled={busy !== null}>
              <Icon name="shield" size={14} /> Sign in as Consumer
            </button>
            <div className="auth-hint">Demo: consumer / consumer123</div>
          </form>

          <form className="auth-option" onSubmit={(e) => submit("admin", e)}>
            <div className="auth-option-head">
              <span className="auth-icon"><Icon name="ledger" size={18} /></span>
              <div>
                <h2>Admin login</h2>
                <p>Everything consumers get, plus the Bank Portal.</p>
              </div>
            </div>
            <div className="field"><span>Username</span>
              <input className="input" value={values.admin.user} onChange={(e) => update("admin", "user", e.target.value)} autoComplete="username" />
            </div>
            <div className="field"><span>Password</span>
              <input className="input" type="password" value={values.admin.pass} onChange={(e) => update("admin", "pass", e.target.value)} autoComplete="current-password" />
            </div>
            <button className="btn btn-primary" type="submit" style={{ width: "100%" }} disabled={busy !== null}>
              <Icon name="ledger" size={14} /> Sign in as Admin
            </button>
            <div className="auth-hint">Demo: admin / admin123</div>
          </form>

          {busy && <div className="auth-hint">Connecting to the backend… local demo fallback remains available.</div>}
          {error && <div className="auth-error">{error}</div>}
        </div>
      </div>
    </div>
  );
}
