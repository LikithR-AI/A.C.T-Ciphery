export type Page =
  | "overview"
  | "provenance"
  | "phishing"
  | "upi"
  | "bank"
  | "maintenance"
  | "globe"
  | "website"
  | "attackPaths"
  | "threatLink"
  | "ledger"
  | "report";

export const pageMeta: Record<Page, { label: string; icon: string; sub: string }> = {
  overview: { label: "Dashboard", icon: "dashboard", sub: "Threat intelligence overview" },
  provenance: { label: "Provenance AI", icon: "evidence", sub: "Digital evidence & authenticity" },
  phishing: { label: "Phishing Scanner", icon: "shield", sub: "URL risk analysis" },
  upi: { label: "UPI Verification", icon: "ledger", sub: "Payment screenshot verification" },
  bank: { label: "Bank Portal", icon: "report", sub: "Transaction management" },
  maintenance: { label: "Machine Health", icon: "activity", sub: "Sensor-based failure prediction" },
  globe: { label: "Threat Globe", icon: "graph", sub: "Global threat map" },
  website: { label: "Website Check", icon: "shield", sub: "Source-level security review" },
  attackPaths: { label: "Attack Paths", icon: "graph", sub: "Predictive exploitation routes" },
  threatLink: { label: "Threat-Link Graph", icon: "link", sub: "Evidence and weakness exposure" },
  ledger: { label: "Integrity Ledger", icon: "ledger", sub: "SHA-256 chain of custody" },
  report: { label: "Report", icon: "report", sub: "Exportable findings" },
};
