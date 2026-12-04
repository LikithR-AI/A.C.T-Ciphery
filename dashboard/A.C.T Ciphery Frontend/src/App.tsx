import { useCallback, useEffect, useMemo, useState } from "react";
import { activeCase, createCase, setActiveCase, useAppStore } from "./lib/store";
import { seedDemoCase } from "./lib/demo";
import { buildThreatGraph } from "./lib/graph";
import { Icon } from "./components/ui";
import { pageMeta, type Page } from "./pages/nav";
import { Overview } from "./pages/Overview";
import { EvidenceLab } from "./pages/EvidenceLab";
import { PhishingScanner } from "./pages/PhishingScanner";
import { UpiVerification } from "./pages/UpiVerification";
import { BankPortal } from "./pages/BankPortal";
import { GlobeView } from "./pages/GlobeView";
import { WebsiteScanner } from "./pages/Website";
import { AttackPaths, ThreatLink } from "./pages/Graphs";
import { ModelLab } from "./pages/ModelLab";
import { Ledger } from "./pages/Ledger";
import { Report } from "./pages/Report";
import { Login } from "./pages/Login";
import { clearSession, loadSession, type Role, type Session } from "./lib/auth";
import { listModels } from "./lib/api";

const NAV_GROUPS: { title: string; pages: Page[] }[] = [
  { title: "Phishing & Fraud Detection", pages: ["phishing", "upi", "bank"] },
  { title: "Provenance AI", pages: ["provenance", "ledger", "report"] },
  { title: "Threat Intelligence", pages: ["globe", "website", "attackPaths", "threatLink"] },
  { title: "ML & Models", pages: ["modelLab"] },
];

export default function App() {
  const state = useAppStore();
  const caseFile = activeCase(state);
  const [session, setSession] = useState<Session | null>(() => loadSession());
  const role: Role | null = session?.role ?? null;
  const [backendModelCount, setBackendModelCount] = useState<number | null>(null);
  const [page, setPage] = useState<Page>("overview");
  const [focusEvidence, setFocusEvidence] = useState<string | null>(null);
  const [demoBusy, setDemoBusy] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [newCaseOpen, setNewCaseOpen] = useState(false);
  const [newCaseName, setNewCaseName] = useState("");
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({
    "Phishing & Fraud Detection": true,
    "Provenance AI": true,
    "Threat Intelligence": true,
  });

  const graph = useMemo(() => buildThreatGraph(caseFile), [caseFile]);
  void graph;

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 6000);
    return () => clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    let cancelled = false;
    if (!session?.token) {
      setBackendModelCount(null);
      return () => { cancelled = true; };
    }
    void listModels(session.token)
      .then((response) => {
        if (!cancelled) setBackendModelCount(response.models.length);
      })
      .catch(() => {
        if (!cancelled) setBackendModelCount(null);
      });
    return () => { cancelled = true; };
  }, [session?.token]);

  const clearFocus = useCallback(() => setFocusEvidence(null), []);

  useEffect(() => {
    if (role !== "admin" && page === "bank") setPage("overview");
  }, [role, page]);

  const logout = () => {
    clearSession();
    setSession(null);
    setPage("overview");
    setFocusEvidence(null);
    setToast(null);
  };

  const runDemo = async () => {
    setDemoBusy(true);
    try {
      const result = await seedDemoCase();
      setPage("overview");
      setToast(
        `Demo case ready — ${result.added} exhibits analysed, ${result.scan.findings.length} application findings, ${
          buildThreatGraph(activeCase()).paths.length
        } attack paths.`
      );
    } catch (err) {
      setToast(`Demo generation failed: ${String(err)}`);
    } finally {
      setDemoBusy(false);
    }
  };

  const navCount = (p: Page): number | null => {
    if (p === "provenance") return caseFile.evidence.length;
    if (p === "website") return caseFile.audits?.length ?? 0;
    if (p === "ledger") return caseFile.evidence.length;
    return null;
  };

  if (!role) {
    return (
      <Login
        onLogin={(nextSession) => {
          setSession(nextSession);
          setPage("overview");
        }}
      />
    );
  }

  const groups = NAV_GROUPS.map((group) => ({
    ...group,
    pages: group.pages.filter((p) => p !== "bank" || role === "admin"),
  })).filter((group) => group.pages.length > 0);

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">ACT</div>
          <div>
            <div className="brand-name">A.C.T Ciphery</div>
            <div className="brand-sub">Explainable AI · Cyber Defense</div>
          </div>
        </div>

        <div>
          <div className="nav-label">Workspace</div>
          <nav className="nav">
            <button
              type="button"
              className={`nav-item ${page === "overview" ? "active" : ""}`}
              onClick={() => setPage("overview")}
            >
              <Icon name={pageMeta.overview.icon} />
              {pageMeta.overview.label}
            </button>
            {groups.map((group) => (
              <div key={group.title} style={{ marginTop: 10 }}>
                <button
                  type="button"
                  className="nav-label"
                  style={{ padding: "0 8px", marginBottom: 4, background: "none", border: "none", cursor: "pointer", width: "100%", textAlign: "left", display: "flex", alignItems: "center", justifyContent: "space-between" }}
                  onClick={() => setOpenGroups((prev) => ({ ...prev, [group.title]: !prev[group.title] }))}
                  aria-expanded={!!openGroups[group.title]}
                >
                  <span>{group.title}</span>
                  <span style={{ fontSize: 10, opacity: 0.7 }}>{openGroups[group.title] ? "▾" : "▸"}</span>
                </button>
                {openGroups[group.title] && group.pages.map((p) => (
                  <button
                    key={p}
                    type="button"
                    className={`nav-item ${page === p ? "active" : ""}`}
                    onClick={() => setPage(p)}
                  >
                    <Icon name={pageMeta[p].icon} />
                    {pageMeta[p].label}
                    {navCount(p) ? <span className="nav-count">{navCount(p)}</span> : null}
                  </button>
                ))}
              </div>
            ))}
          </nav>
        </div>

        <div className="sidebar-foot">
          <div className="case-card">
            <div className="ref">{caseFile.reference}</div>
            <select value={caseFile.id} onChange={(e) => setActiveCase(e.target.value)} aria-label="Active case">
              {state.cases.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
          <button className="btn btn-sm" type="button" onClick={() => setNewCaseOpen(true)}>
            <Icon name="plus" size={13} /> New case
          </button>
          <button className="btn btn-sm btn-ghost" type="button" onClick={runDemo} disabled={demoBusy}>
            <Icon name="spark" size={13} /> {demoBusy ? "Building…" : "Load demo"}
          </button>
          <div className="legend">
            LOCAL ANALYSIS ENGINE
            <br />
            SHA-256 · STATEMENT OF LIMITS
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="crumbs">
            Workspace <b>{caseFile.reference}</b> <span>/</span> <b>{pageMeta[page].label}</b>
          </div>
          <div className="topbar-spacer" />
          <div className="topbar-status">
            <span className="dot" /> Analysis engine ready · runs on this device
          </div>
          {session?.token && <span className="chip chip-cyan">Backend ML · {backendModelCount ?? "…"} models</span>}
          {!session?.token && <span className="chip">Local demo mode</span>}
          <span className="chip">{caseFile.evidence.length} exhibits</span>
          <span className={`chip ${role === "admin" ? "chip-cyan" : ""}`}>
            {role === "admin" ? "Admin session" : "Consumer session"}
          </span>
          <button className="btn btn-sm btn-ghost" type="button" onClick={logout}>
            Log out
          </button>
          <button className="btn btn-sm btn-primary" type="button" onClick={() => setNewCaseOpen(true)}>
            <Icon name="plus" size={13} /> New case
          </button>
        </header>

        <div className="content">
          {page === "overview" && (
            <Overview
              isAdmin={role === "admin"}
              onNavigate={setPage}
              onDemo={runDemo}
              demoBusy={demoBusy}
              onOpenEvidence={(id) => {
                setFocusEvidence(id);
                setPage("provenance");
              }}
            />
          )}
          {page === "provenance" && <EvidenceLab focusId={focusEvidence} onConsumed={clearFocus} />}
          {page === "phishing" && <PhishingScanner />}
          {page === "upi" && <UpiVerification />}
          {page === "bank" && <BankPortal isAdmin={role === "admin"} />}
          {page === "globe" && <GlobeView />}
          {page === "website" && <WebsiteScanner />}
          {page === "attackPaths" && <AttackPaths />}
          {page === "threatLink" && <ThreatLink />}
          {page === "modelLab" && <ModelLab />}
          {page === "ledger" && <Ledger />}
          {page === "report" && <Report />}
        </div>
      </main>

      {newCaseOpen && (
        <div className="modal-backdrop" onClick={() => setNewCaseOpen(false)}>
          <div className="modal" style={{ width: 480 }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-head">
              <Icon name="plus" />
              <div style={{ flex: 1 }}>
                <h2 style={{ fontSize: 16 }}>Open a new case</h2>
                <div className="tiny muted" style={{ marginTop: 3 }}>
                  Exhibits, scans and the integrity ledger are scoped per case.
                </div>
              </div>
              <button className="close-btn" type="button" onClick={() => setNewCaseOpen(false)}>
                <Icon name="close" size={14} />
              </button>
            </div>
            <div className="modal-body stack">
              <div className="field">
                <span>Case name</span>
                <input
                  className="input"
                  autoFocus
                  placeholder="e.g. Riverside extortion — exhibits"
                  value={newCaseName}
                  onChange={(e) => setNewCaseName(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && newCaseName.trim()) {
                      createCase(newCaseName);
                      setNewCaseName("");
                      setNewCaseOpen(false);
                      setPage("provenance");
                      setToast("New case opened. Add exhibits to begin.");
                    }
                  }}
                />
              </div>
              <div className="row" style={{ justifyContent: "flex-end" }}>
                <button className="btn btn-ghost" type="button" onClick={() => setNewCaseOpen(false)}>
                  Cancel
                </button>
                <button
                  className="btn btn-primary"
                  type="button"
                  disabled={!newCaseName.trim()}
                  onClick={() => {
                    createCase(newCaseName);
                    setNewCaseName("");
                    setNewCaseOpen(false);
                    setPage("provenance");
                    setToast("New case opened. Add exhibits to begin.");
                  }}
                >
                  Create case
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}
