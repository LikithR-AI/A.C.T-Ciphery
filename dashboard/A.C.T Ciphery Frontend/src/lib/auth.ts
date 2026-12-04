export type Role = "consumer" | "admin";
export type SessionSource = "backend";

export interface Session {
  role: Role;
  username: string;
  token?: string;
  source: SessionSource;
}
const KEY = "act-ciphery.session.v1";

export function loadSession(): Session | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Session;
    if ((parsed.role !== "consumer" && parsed.role !== "admin") || !parsed.username || parsed.source !== "backend" || !parsed.token) return null;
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

export function clearSession() {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}
