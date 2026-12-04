import { useEffect, useState } from "react";
import { addTxn, getTxns, subscribeBank, updateTxnStatus, BANKS } from "../lib/bank";
import { BANK_DEMOS } from "../lib/demos";
import { speak } from "../lib/voice";

export function BankPortal({ isAdmin }: { isAdmin: boolean }) {
  const [txns, setTxns] = useState(getTxns());
  const [form, setForm] = useState({ txnId: "", amount: 100, beneficiary: "", account: "", ifsc: "SBIN0001234", status: "completed" as "completed" | "pending" | "failed", bank: "State Bank of India" });

  useEffect(() => { const unsub = subscribeBank(() => setTxns(getTxns())); return () => { unsub(); }; }, []);

  const add = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.txnId.trim() || !form.beneficiary.trim()) { alert("Txn ID and beneficiary required"); return; }
    if (getTxns().some((t) => t.txnId.trim().toUpperCase() === form.txnId.trim().toUpperCase())) {
      alert("That transaction ID already exists.");
      return;
    }
    addTxn({ txnId: form.txnId, amount: form.amount, beneficiary: form.beneficiary, account: form.account, ifsc: form.ifsc, status: form.status });
    setForm({ txnId: "", amount: 100, beneficiary: "", account: "", ifsc: "SBIN0001234", status: "completed", bank: "State Bank of India" });
    speak("Transaction added to bank database.");
  };

  const addDemo = (demo: (typeof BANK_DEMOS)[number]) => {
    if (getTxns().some((t) => t.txnId === demo.txnId)) {
      speak("That demo transaction is already in the bank database.");
      return;
    }
    addTxn({
      txnId: demo.txnId,
      amount: demo.amount,
      beneficiary: demo.beneficiary,
      account: demo.account,
      ifsc: demo.ifsc,
      status: demo.status,
      note: demo.note,
    });
    speak(`${demo.kind === "good" ? "Good" : "Bad"} demo transaction added to the bank database.`);
  };

  if (!isAdmin) {
    return (
      <div className="stack" style={{ gap: 16, maxWidth: 520 }}>
        <div className="page-head">
          <div>
            <div className="eyebrow">Admin only</div>
            <h1 className="page-title">Bank Portal is restricted</h1>
            <p className="page-sub">Log out and sign in with the admin account to manage transactions. Consumers can still verify payments in UPI Verification.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="stack" style={{ gap: 16 }}>
      <div className="page-head">
        <div>
          <div className="eyebrow">Bank portal · admin</div>
          <h1 className="page-title">Transaction management</h1>
          <p className="page-sub">Add a transaction here; it becomes verifiable immediately on the consumer side in UPI Verification.</p>
        </div>
        <span className="chip chip-cyan">Admin session</span>
      </div>

      <section className="card card-pad">
        <div className="demo-strip" style={{ marginTop: 0 }}>
          <span className="label">Transaction demos</span>
          {BANK_DEMOS.map((demo) => (
            <button
              key={demo.label}
              type="button"
              className={`btn btn-sm ${demo.kind === "good" ? "btn-ok" : "btn-danger"}`}
              title={demo.note}
              onClick={() => addDemo(demo)}
            >
              {demo.label}
            </button>
          ))}
        </div>
        <p className="tiny muted" style={{ marginTop: 8 }}>
          Good demos add completed records. Bad demos add failed or pending records for fraud review. The same records appear in the consumer's UPI Verification table.
        </p>
      </section>

      <section className="card card-pad">
        <form className="grid-2" onSubmit={add}>
          <div className="field"><span>Txn ID</span><input className="input" value={form.txnId} onChange={(e) => setForm({ ...form, txnId: e.target.value })} /></div>
          <div className="field"><span>Amount</span><input className="input" type="number" value={form.amount} onChange={(e) => setForm({ ...form, amount: Number(e.target.value) })} /></div>
          <div className="field"><span>Beneficiary</span><input className="input" value={form.beneficiary} onChange={(e) => setForm({ ...form, beneficiary: e.target.value })} /></div>
          <div className="field"><span>Account</span><input className="input" value={form.account} onChange={(e) => setForm({ ...form, account: e.target.value })} /></div>
          <div className="field"><span>Bank</span>
            <select className="input" value={form.bank} onChange={(e) => setForm({ ...form, bank: e.target.value })}>
              {BANKS.map((b) => <option key={b.code} value={b.name}>{b.name}</option>)}
            </select>
          </div>
          <div className="field"><span>IFSC</span><input className="input" value={form.ifsc} onChange={(e) => setForm({ ...form, ifsc: e.target.value })} /></div>
          <div className="field"><span>Status</span>
            <select className="input" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value as any })}>
              <option value="completed">Completed</option>
              <option value="pending">Pending</option>
              <option value="failed">Failed</option>
            </select>
          </div>
          <div className="row" style={{ gridColumn: "1 / -1" }}>
            <button className="btn btn-primary" type="submit">Add transaction</button>
          </div>
        </form>
      </section>

      <section className="card card-pad">
        <div className="card-title" style={{ marginBottom: 8 }}>Bank database</div>
        <table className="table">
          <thead><tr><th>Txn ID</th><th>Amount</th><th>Beneficiary</th><th>Status</th><th>Bank</th><th>Action</th></tr></thead>
          <tbody>
            {txns.map((t) => (
              <tr key={t.id}>
                <td className="mono">{t.txnId}</td><td>{t.amount}</td><td>{t.beneficiary}</td><td>{t.status}</td><td>{t.ifsc?.slice(0, 4)}</td>
                <td><button className="btn btn-sm" onClick={() => updateTxnStatus(t.id, t.status === "completed" ? "failed" : "completed")}>Toggle</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
