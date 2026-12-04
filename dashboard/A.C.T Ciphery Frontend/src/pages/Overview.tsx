import { useState } from "react";
import { useAppStore, activeCase } from "../lib/store";
import { speak } from "../lib/voice";
import { Icon } from "../components/ui";
import type { Page } from "./nav";

export function Overview({
  isAdmin,
  onNavigate,
  onDemo,
  demoBusy,
}: {
  isAdmin: boolean;
  onNavigate: (page: Page) => void;
  onDemo?: () => void;
  demoBusy?: boolean;
  onOpenEvidence?: (id: string) => void;
}) {
  const state = useAppStore();
  const caseFile = activeCase(state);
  const evidence = caseFile.evidence;
  const [view, setView] = useState<"main" | "demo">("main");

  const panels = [
    {
      title: "Phishing & Fraud Detection",
      accent: "var(--red)",
      items: [
        { label: "Phishing URL Scanner", page: "phishing" as Page, desc: "Analyse suspicious links offline" },
        { label: "UPI Verification", page: "upi" as Page, desc: "Verify payment screenshots" },
        ...(isAdmin
          ? [{ label: "Bank Portal", page: "bank" as Page, desc: "Manage bank transactions" }]
          : []),
      ],
    },
    {
      title: "Provenance AI",
      accent: "var(--cyan)",
      items: [
        { label: "Evidence Lab", page: "provenance" as Page, desc: "Digital evidence & authenticity" },
        { label: "Integrity Ledger", page: "ledger" as Page, desc: "SHA-256 chain of custody" },
        { label: "Report", page: "report" as Page, desc: "Exportable findings" },
      ],
    },
    {
      title: "Threat Intelligence",
      accent: "var(--violet)",
      items: [
        { label: "Threat Globe", page: "globe" as Page, desc: "Global threat map" },
        { label: "Website Check", page: "website" as Page, desc: "Source-level security review" },
      ],
    },
    {
      title: "Predictive Maintenance",
      accent: "var(--orange, #f5b84b)",
      items: [
        { label: "Machine Health", page: "maintenance" as Page, desc: "Failure, anomaly and RUL analysis" },
      ],
    },
  ];

  return (
    <div className="stack" style={{ gap: 18 }}>
      <section className="hero">
        <div className="hero-top">
          <div>
            <div className="eyebrow">{view === "demo" ? "Demo workspace" : "A.C.T Ciphery"}</div>
            <h1>
              {view === "demo" ? (
                <>Try every module with <em>sample data</em></>
              ) : (
                <>Explainable AI for <em>Cyber Defense</em></>
              )}
            </h1>
            <p>
              {view === "demo"
                ? "This page puts the demo tools first. Load a ready-made case or open any function and use its two good and two bad example buttons."
                : "Specialised risk engines, one auditable investigation workflow. Clear evidence, explicit uncertainty and actionable next steps."}
            </p>
          </div>
          <div className="mode-switch" role="group" aria-label="Page view">
            <button
              type="button"
              className={view === "main" ? "active" : ""}
              aria-pressed={view === "main"}
              onClick={() => setView("main")}
            >
              Main page
            </button>
            <button
              type="button"
              className={view === "demo" ? "active" : ""}
              aria-pressed={view === "demo"}
              onClick={() => setView("demo")}
            >
              Demo page
            </button>
          </div>
        </div>

        <div className="hero-actions">
          {view === "demo" ? (
            <>
              <button className="btn btn-primary" onClick={onDemo} disabled={demoBusy}>
                <Icon name="spark" size={14} /> {demoBusy ? "Building demo…" : "Load demo case"}
              </button>
              <button className="btn" onClick={() => onNavigate("phishing")}>
                Good &amp; bad link demos
              </button>
              <button className="btn" onClick={() => onNavigate("upi")}>
                Good &amp; bad payment demos
              </button>
            </>
          ) : (
            <>
              <button className="btn btn-primary" onClick={() => { onNavigate("phishing"); speak("Opening phishing scanner."); }}>
                Scan a URL
              </button>
              <button className="btn" onClick={() => onNavigate("provenance")}>Analyse evidence</button>
              <button className="btn" onClick={() => onNavigate("globe")}>Threat globe</button>
            </>
          )}
        </div>
      </section>

      {view === "demo" && (
        <section className="card card-pad demo-banner">
          <div className="row" style={{ justifyContent: "space-between", gap: 10 }}>
            <b>Demo mode is on</b>
            <span className="chip chip-cyan">Sample data only</span>
          </div>
          <p className="tiny muted" style={{ marginTop: 8, lineHeight: 1.65 }}>
            Every function has two good and two bad examples. Phishing Scanner and UPI Verification are open to
            consumers; Bank Portal is an admin-only tool. Loading demo data creates a separate demo case with analysed
            exhibits and application findings.
          </p>
        </section>
      )}

      <div className="grid-3">
        {panels.map((panel) => (
          <section key={panel.title} className="card card-pad" style={{ borderTop: `2px solid ${panel.accent}` }}>
            <div className="card-title" style={{ marginBottom: 12, color: panel.accent }}>{panel.title}</div>
            <div className="stack" style={{ gap: 8 }}>
              {panel.items.map((it) => (
                <button key={it.label} type="button" className="dash-row" onClick={() => onNavigate(it.page)}>
                  <span className="dash-row-main">
                    <b>{it.label}</b>
                    <em>{it.desc}</em>
                  </span>
                  <Icon name="arrow" size={12} />
                </button>
              ))}
            </div>
          </section>
        ))}
      </div>

      <section className="card card-pad">
        <div className="card-title" style={{ marginBottom: 8 }}>System status</div>
        <div className="row" style={{ gap: 16, flexWrap: "wrap" }}>
          <span className="chip chip-cyan">Engine ready</span>
          <span className="chip">Exhibits: {evidence.length}</span>
          <span className="chip">Offline analysis</span>
          <span className="chip">Browser voice assistance</span>
          <span className="chip">{isAdmin ? "Admin tools enabled" : "Consumer view"}</span>
        </div>
      </section>
    </div>
  );
}
