import { useState } from "react";
import { registerBackend, loginBackend } from "../lib/api";
import { saveBackendSession, type Session } from "../lib/auth";
import { Icon } from "../components/ui";

export function Login({ onLogin }: { onLogin: (session: Session) => void }) {
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [values, setValues] = useState({ user: "", pass: "", confirm: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const switchMode = (next: "login" | "signup") => {
    setMode(next);
    setError(null);
  };

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (mode === "signup" && values.pass !== values.confirm) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const backend = mode === "signup"
        ? await registerBackend(values.user.trim(), values.pass)
        : await loginBackend(values.user.trim(), values.pass);
      onLogin(saveBackendSession(backend.user.username, backend.user.role, backend.access_token));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  const signup = mode === "signup";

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
          <div className="eyebrow" style={{ marginTop: 26 }}>Secure access</div>
          <h1>{signup ? "Create your workspace account" : "Sign in to your workspace"}</h1>
          <p>
            {signup
              ? "Create one account for the investigation workspace. New public accounts receive consumer access; administrators control bank and investigation permissions."
              : "One account unlocks the complete A.C.T. Forensics workspace. Access to bank administration and investigation controls is enforced by the backend role attached to your account."}
          </p>
          <div className="auth-facts">
            <span className="chip chip-cyan">JWT protected</span>
            <span className="chip">Evidence is private</span>
            <span className="chip">Role-based controls</span>
          </div>
          <p className="tiny muted" style={{ marginTop: 14, lineHeight: 1.6 }}>
            {signup
              ? "Your password is sent only to the backend registration endpoint and is stored as a server-side hash."
              : <>Use your existing account, for example <span className="mono">tester</span>, with the password configured in the backend environment.</>}
          </p>
        </div>

        <div className="auth-options auth-single">
          <form className="auth-option auth-backend-option" onSubmit={(event) => void submit(event)}>
            <div className="auth-tabs" role="tablist" aria-label="Account access mode">
              <button type="button" className={mode === "login" ? "active" : ""} onClick={() => switchMode("login")}>Sign in</button>
              <button type="button" className={mode === "signup" ? "active" : ""} onClick={() => switchMode("signup")}>Sign up</button>
            </div>
            <div className="auth-option-head">
              <span className="auth-icon"><Icon name={signup ? "plus" : "spark"} size={18} /></span>
              <div>
                <h2>{signup ? "New workspace account" : "Workspace login"}</h2>
                <p>{signup ? "Register securely with the FastAPI service." : "Connect securely to the FastAPI service and your investigation data."}</p>
              </div>
            </div>
            <div className="auth-backend-fields">
              <div className="field">
                <span>Username</span>
                <input className="input" value={values.user} onChange={(event) => setValues({ ...values, user: event.target.value })} autoComplete="username" minLength={3} required />
              </div>
              <div className="field">
                <span>Password</span>
                <input className="input" type="password" value={values.pass} onChange={(event) => setValues({ ...values, pass: event.target.value })} autoComplete={signup ? "new-password" : "current-password"} minLength={12} required />
              </div>
              {signup && <div className="field" style={{ gridColumn: "1 / -1" }}>
                <span>Confirm password</span>
                <input className="input" type="password" value={values.confirm} onChange={(event) => setValues({ ...values, confirm: event.target.value })} autoComplete="new-password" minLength={12} required />
              </div>}
            </div>
            <button className="btn btn-primary" type="submit" disabled={busy}>
              <Icon name={signup ? "plus" : "spark"} size={14} /> {busy ? (signup ? "Creating account…" : "Signing in…") : (signup ? "Create account" : "Sign in")}
            </button>
            <div className="auth-hint">Authentication is handled by the backend service.</div>
            {error && <div className="auth-error">{signup ? "Sign-up failed" : "Sign-in failed"}: {error}</div>}
          </form>
        </div>
      </div>
    </div>
  );
}
