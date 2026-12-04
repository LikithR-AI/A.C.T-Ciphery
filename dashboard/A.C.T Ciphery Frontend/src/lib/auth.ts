export type Role = "consumer" | "admin";
export type SessionSource = "backend" | "demo";

export interface Session {
  role: Role;
  username: string;
  token?: string;
  source: SessionSource;
}

export const DEMO_ACCOUNTS: Record<Role, { user: string; pass: string; label: string }> = {
  consumer: { user: "consumer", pass: "consumer123", label: "Consumer" },
  admin: { user: "admin", pass: "admin123", label: "Admin" },
};

const KEY = "act-ciphery.session.v1";

export function loadSession(): Session | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Session;
    if ((parsed.role !== "consumer" && parsed.role !== "admin") || !parsed.username) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function saveSession(session: Session) {
  try {
    localStorage.setItem(KEY, JSON.stringify(session));
  } catch {
    /* session still works in memory */
  }
}

export function saveBackendSession(username: string, role: string, token: string): Session {
  const session: Session = { username, token, role: role === "admin" ? "admin" : "consumer", source: "backend" };
  saveSession(session);
  return session;
}

export function saveDemoSession(role: Role): Session {
  const session: Session = { role, username: DEMO_ACCOUNTS[role].user, source: "demo" };
  saveSession(session);
  return session;
}

export function loadRole(): Role | null {
  return loadSession()?.role ?? null;
}

export function saveRole(role: Role) {
  saveDemoSession(role);
}

export function clearSession() {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}

export const clearRole = clearSession;
