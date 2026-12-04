export interface BankTxn {
  id: string;
  txnId: string;
  amount: number;
  beneficiary: string;
  account: string;
  ifsc: string;
  status: "completed" | "pending" | "failed";
  createdAt: string;
  note?: string;
}

export const BANKS = [
  { name: "State Bank of India", code: "SBI", ifscPrefix: "SBIN" },
  { name: "HDFC Bank", code: "HDFC", ifscPrefix: "HDFC" },
  { name: "ICICI Bank", code: "ICICI", ifscPrefix: "ICIC" },
  { name: "Axis Bank", code: "AXIS", ifscPrefix: "UTIB" },
  { name: "Kotak Mahindra Bank", code: "KOTAK", ifscPrefix: "KKBK" },
  { name: "Punjab National Bank", code: "PNB", ifscPrefix: "PUNB" },
  { name: "Bank of Baroda", code: "BOB", ifscPrefix: "BARB" },
  { name: "Canara Bank", code: "CANARA", ifscPrefix: "CNRB" },
  { name: "Union Bank of India", code: "UNION", ifscPrefix: "UBIN" },
  { name: "Indian Bank", code: "INDIAN", ifscPrefix: "IDIB" },
  { name: "Yes Bank", code: "YES", ifscPrefix: "YESB" },
  { name: "IndusInd Bank", code: "INDUSIND", ifscPrefix: "INDB" },
];

export const DEFAULT_BANKS = ["State Bank of India", "HDFC Bank", "ICICI Bank"];

const KEY = "act-ciphery.bank.v1";

function load(): BankTxn[] {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as BankTxn[]) : seed();
  } catch {
    return seed();
  }
}

function seed(): BankTxn[] {
  const now = new Date().toISOString();
  return [
    { id: "t1", txnId: "TXN9A2F4C1B", amount: 100, beneficiary: "Rahul Sharma", account: "XXXX1234", ifsc: "SBIN0001234", status: "completed", createdAt: now, note: "Verified payment" },
    { id: "t2", txnId: "TXN7B8D2E3F", amount: 1000, beneficiary: "Priya Verma", account: "XXXX5678", ifsc: "HDFC0005678", status: "completed", createdAt: now, note: "Verified payment" },
  ];
}

let txns: BankTxn[] = load();
const listeners = new Set<() => void>();
function commit() { try { localStorage.setItem(KEY, JSON.stringify(txns)); } catch { /* ignore */ } listeners.forEach((l) => l()); }

export function subscribeBank(l: () => void) { listeners.add(l); return () => listeners.delete(l); }
export function getTxns(): BankTxn[] { return txns; }
export function addTxn(t: Omit<BankTxn, "id" | "createdAt">): BankTxn {
  const txn: BankTxn = { ...t, id: `t${Date.now()}`, createdAt: new Date().toISOString() };
  txns = [txn, ...txns];
  commit();
  return txn;
}
export function findTxn(txnId: string): BankTxn | undefined {
  return txns.find((t) => t.txnId.trim().toUpperCase() === txnId.trim().toUpperCase());
}
export function updateTxnStatus(id: string, status: BankTxn["status"]) {
  txns = txns.map((t) => (t.id === id ? { ...t, status } : t));
  commit();
}

// Phishing URL features
export interface UrlFeatures {
  url: string;
  length: number;
  hostLength: number;
  dots: number;
  hyphens: number;
  digits: number;
  hasIp: boolean;
  hasHttps: boolean;
  subdomainDepth: number;
  suspiciousKeywords: string[];
  isShortener: boolean;
  hasPunycode: boolean;
  pathLength: number;
}

const SHORTENERS = ["bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly", "cutt.ly", "rb.gy"];
const SUSPICIOUS_KW = ["login", "verify", "account", "update", "secure", "bank", "password", "signin", "confirm", "wallet", "free", "prize", "winner"];

export function extractUrlFeatures(raw: string): UrlFeatures | null {
  let url = raw.trim();
  if (!url) return null;
  if (!/^https?:\/\//i.test(url)) url = "http://" + url;
  let u: URL;
  try { u = new URL(url); } catch { return null; }
  const host = u.hostname;
  const suspiciousKeywords = SUSPICIOUS_KW.filter((k) => (url.toLowerCase().includes(k)));
  return {
    url: raw.trim(),
    length: raw.trim().length,
    hostLength: host.length,
    dots: (host.match(/\./g) || []).length,
    hyphens: (host.match(/-/g) || []).length,
    digits: (host.match(/\d/g) || []).length,
    hasIp: /^\d{1,3}(\.\d{1,3}){3}$/.test(host),
    hasHttps: u.protocol === "https:",
    subdomainDepth: Math.max(0, host.split(".").length - 2),
    suspiciousKeywords,
    isShortener: SHORTENERS.some((s) => host === s || host.endsWith("." + s)),
    hasPunycode: host.includes("xn--"),
    pathLength: u.pathname.length,
  };
}

export function scoreUrl(f: UrlFeatures): { score: number; reasons: string[] } {
  let score = 0;
  const reasons: string[] = [];
  if (f.length > 75) { score += 10; reasons.push("Unusually long URL"); }
  if (f.hostLength > 30) { score += 8; reasons.push("Long hostname"); }
  if (f.dots > 3) { score += 12; reasons.push("Many subdomains/dots"); }
  if (f.hyphens > 2) { score += 8; reasons.push("Multiple hyphens in domain"); }
  if (f.digits > 4) { score += 8; reasons.push("Many digits in domain"); }
  if (f.hasIp) { score += 35; reasons.push("IP address used instead of domain"); }
  if (!f.hasHttps) { score += 12; reasons.push("No HTTPS"); }
  if (f.subdomainDepth > 2) { score += 12; reasons.push("Deep subdomain nesting"); }
  if (f.suspiciousKeywords.length) { score += 8 * Math.min(3, f.suspiciousKeywords.length); reasons.push(`Suspicious keywords: ${f.suspiciousKeywords.slice(0, 5).join(", ")}`); }
  if (f.isShortener) { score += 10; reasons.push("URL shortener used"); }
  if (f.hasPunycode) { score += 25; reasons.push("Punycode (possible homograph attack)"); }
  if (f.pathLength > 60) { score += 6; reasons.push("Long path"); }
  // brand impersonation heuristic
  const brands = ["paypal", "google", "amazon", "microsoft", "apple", "facebook", "netflix", "bank"];
  const lower = f.url.toLowerCase();
  for (const b of brands) {
    if (lower.includes(b) && !new RegExp(`(^|\\.)${b}\\.`, "i").test(f.url)) {
      score += 20; reasons.push(`Brand impersonation signal: "${b}" in URL but domain does not match`); break;
    }
  }
  return { score: Math.min(100, score), reasons };
}
