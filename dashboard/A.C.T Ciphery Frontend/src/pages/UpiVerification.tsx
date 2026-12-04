import { useEffect, useRef, useState } from "react";
import { BANKS, findTxn, getTxns, addTxn, subscribeBank } from "../lib/bank";
import { UPI_DEMOS } from "../lib/demos";
import { speak } from "../lib/voice";

export function UpiVerification() {
  const [bank, setBank] = useState("State Bank of India");
  const [txnId, setTxnId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [claimedAmount, setClaimedAmount] = useState("");
  const [claimedBeneficiary, setClaimedBeneficiary] = useState("");
  const [result, setResult] = useState<string | null>(null);
  const [status, setStatus] = useState<"ok" | "bad" | "unknown">("unknown");
  const [checks, setChecks] = useState<{ name: string; status: string; detail: string }[]>([]);
  const [txns, setTxns] = useState(getTxns());
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const unsub = subscribeBank(() => setTxns(getTxns()));
    return () => { unsub(); };
  }, []);

  const runChecks = (id: string, tx: ReturnType<typeof findTxn>, amt: string, ben: string) => {
    const c: { name: string; status: string; detail: string }[] = [];
    c.push({ name: "Transaction ID format", status: /^TXN[A-Z0-9]{6,}$/i.test(id.trim()) ? "pass" : "warn", detail: "Expected format TXN followed by alphanumeric characters." });
    if (!tx) {
      c.push({ name: "Bank record lookup", status: "fail", detail: "No matching transaction in bank database." });
      return c;
    }
    c.push({ name: "Bank record lookup", status: "pass", detail: `Found in ${bank} records.` });
    const amtOk = amt ? Number(amt) === tx.amount : true;
    c.push({ name: "Amount match", status: amtOk ? "pass" : "fail", detail: amtOk ? `Claimed ${amt || tx.amount} matches bank record ${tx.amount}.` : `Claimed ${amt} but bank record shows ${tx.amount}.` });
    c.push({ name: "Transaction status", status: tx.status === "completed" ? "pass" : tx.status === "pending" ? "warn" : "fail", detail: `Bank status: ${tx.status}.` });
    c.push({ name: "Beneficiary match", status: ben && ben.toLowerCase() !== tx.beneficiary.toLowerCase() ? "fail" : "pass", detail: ben ? (ben.toLowerCase() === tx.beneficiary.toLowerCase() ? `Beneficiary ${tx.beneficiary} confirmed.` : `Claimed ${ben} but bank shows ${tx.beneficiary}.`) : `Bank beneficiary: ${tx.beneficiary}.` });
    return c;
  };

  const verifyWith = (id: string, amt: string, ben: string) => {
    const tx = findTxn(id);
    const c = runChecks(id, tx, amt, ben);
    setChecks(c);
    if (!tx) {
      setStatus("bad");
      setResult("Transaction ID not found in bank records. This payment appears FAKE. Reporting to bank.");
      speak("Transaction ID not found in bank records. This payment appears fake. Reporting to the bank.");
      return;
    }
    const amtOk = amt ? Number(amt) === tx.amount : true;
    const benOk = ben ? ben.toLowerCase() === tx.beneficiary.toLowerCase() : true;
    if (!amtOk || !benOk) {
      setStatus("bad");
      setResult(`Mismatch detected: ${!amtOk ? `amount claimed ${amt} vs bank ${tx.amount}` : ""} ${!benOk ? `beneficiary claimed ${ben} vs bank ${tx.beneficiary}` : ""}. Possible screenshot tampering. Reporting to bank.`);
      speak("Mismatch detected. Reporting to the bank.");
      return;
    }
    setStatus("ok");
    setResult(`Verified: transaction ${tx.txnId} exists in ${bank}. Amount ${tx.amount} to ${tx.beneficiary}. Status: ${tx.status}.`);
    speak(`Payment verified. Transaction exists for ${tx.amount} rupees to ${tx.beneficiary}.`);
  };

  const verify = () => verifyWith(txnId, claimedAmount, claimedBeneficiary);

  const applyDemo = (demo: (typeof UPI_DEMOS)[number]) => {
    setBank(demo.bank);
    setTxnId(demo.txnId);
    setClaimedAmount(demo.amount);
    setClaimedBeneficiary(demo.beneficiary);
    setFile(null);
    verifyWith(demo.txnId, demo.amount, demo.beneficiary);
  };

  const verifyScreenshot = async () => {
    if (!file) return;
    // Simulated extraction: in a real system OCR reads txn id & amount from the image.
    setResult("Simulating screenshot OCR... Please confirm the extracted Transaction ID and amount below, then click Verify.");
    speak("Simulating screenshot analysis. Please confirm the extracted details.");
  };

  const reportToBank = () => {
    speak("Fake or mismatched payment reported to the bank fraud desk.");
    alert(`Reported to ${bank} (demo). Transaction ${txnId || "(unknown)"} flagged as suspicious.`);
  };

  const addDemoBankTxn = () => {
    addTxn({ txnId: `TXN${Math.random().toString(36).slice(2, 10).toUpperCase()}`, amount: 500, beneficiary: "Demo User", account: "XXXX9999", ifsc: "SBIN0009999", status: "completed", note: "Demo added" });
    speak("Demo transaction added to bank database.");
  };

  return (
    <div className="stack" style={{ gap: 16 }}>
      <div className="page-head">
        <div>
          <div className="eyebrow">UPI payment verification</div>
          <h1 className="page-title">Verify a UPI payment screenshot</h1>
          <p className="page-sub">Upload a screenshot or enter a Transaction ID. We check the bank database to confirm the payment really happened, the amount matches, and the beneficiary is correct. Fake or mismatched payments can be reported to the bank.</p>
        </div>
        <div className="row" style={{ gap: 8 }}>
          <button className="btn btn-sm" onClick={addDemoBankTxn}>Add demo bank txn</button>
        </div>
      </div>

      <section className="card card-pad stack" style={{ gap: 12 }}>
        <div className="demo-strip" style={{ marginTop: 0 }}>
          <span className="label">Payment demos</span>
          {UPI_DEMOS.map((demo) => (
            <button
              key={demo.label}
              type="button"
              className={`btn btn-sm ${demo.kind === "good" ? "btn-ok" : "btn-danger"}`}
              title={demo.note}
              onClick={() => applyDemo(demo)}
            >
              {demo.label}
            </button>
          ))}
        </div>
        <div className="field"><span>Bank</span>
          <select className="input" value={bank} onChange={(e) => setBank(e.target.value)}>
            {BANKS.map((b) => <option key={b.code} value={b.name}>{b.name}</option>)}
          </select>
        </div>
        <div className="field"><span>Upload UPI screenshot</span>
          <input ref={fileInput} type="file" accept="image/*" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        </div>
        <button className="btn btn-sm" type="button" onClick={() => void verifyScreenshot()} disabled={!file}>Analyse screenshot (simulated OCR)</button>
        <div className="field"><span>Or enter Transaction ID manually</span>
          <input className="input" placeholder="TXN9A2F4C1B" value={txnId} onChange={(e) => setTxnId(e.target.value)} />
        </div>
        <div className="grid-2">
          <div className="field"><span>Claimed amount (from screenshot)</span>
            <input className="input" type="number" placeholder="1000" value={claimedAmount} onChange={(e) => setClaimedAmount(e.target.value)} />
          </div>
          <div className="field"><span>Claimed beneficiary</span>
            <input className="input" placeholder="Rahul Sharma" value={claimedBeneficiary} onChange={(e) => setClaimedBeneficiary(e.target.value)} />
          </div>
        </div>
        <div className="row" style={{ gap: 10 }}>
          <button className="btn btn-primary" onClick={verify} disabled={!txnId.trim()}>Verify payment</button>
          {status === "bad" && <button className="btn btn-danger" onClick={reportToBank}>Report to bank</button>}
        </div>
      </section>

      {result && (
        <section className={`card card-pad ${status === "ok" ? "tone-ok" : status === "bad" ? "tone-danger" : ""}`}>
          <h2>{status === "ok" ? "VERIFIED" : status === "bad" ? "FAKE / MISMATCH" : "UNKNOWN"}</h2>
          <p style={{ marginTop: 6, color: "var(--muted)" }}>{result}</p>
          {checks.length > 0 && (
            <div style={{ marginTop: 12 }}>
              <div className="card-title" style={{ marginBottom: 6 }}>Analysis performed</div>
              <ul style={{ paddingLeft: 18, color: "var(--muted)", fontSize: 12.5, lineHeight: 1.7 }}>
                {checks.map((c) => <li key={c.name}><b>{c.name}:</b> {c.status.toUpperCase()} — {c.detail}</li>)}
              </ul>
            </div>
          )}
        </section>
      )}

      <section className="card card-pad">
        <div className="card-title" style={{ marginBottom: 8 }}>Bank records (shared with the Bank Portal)</div>
        <table className="table">
          <thead><tr><th>Txn ID</th><th>Amount</th><th>Beneficiary</th><th>Status</th><th>Bank</th></tr></thead>
          <tbody>
            {txns.map((t) => (
              <tr key={t.id}><td className="mono">{t.txnId}</td><td>{t.amount}</td><td>{t.beneficiary}</td><td>{t.status}</td><td>{t.ifsc?.slice(0, 4)}</td></tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card card-pad">
        <div className="card-title" style={{ marginBottom: 6 }}>How UPI verification works</div>
        <p className="tiny muted" style={{ lineHeight: 1.6 }}>
          1. The screenshot is analysed (simulated OCR here) to extract Transaction ID, amount and beneficiary. 2. The Transaction ID is looked up in the bank database. 3. Amount and beneficiary are compared against the bank record. 4. If the ID is missing or any field mismatches, the payment is flagged FAKE and can be reported to the bank. 5. Transactions added by an admin in the Bank Portal appear here immediately.
        </p>
      </section>
    </div>
  );
}
