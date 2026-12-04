import { useEffect, useMemo, useState } from "react";
import { analyzeUrl, getModelVersions, listModels, predictModel, type BackendModel } from "../lib/api";
import { loadSession } from "../lib/auth";
import { Empty, Icon } from "../components/ui";

const DIRECT_MODELS = new Set([
  "maintenance_failure_best",
  "maintenance_anomaly",
  "metropt_failure_best",
  "maintenance_rul_best",
  "transaction_fraud_best",
  "transaction_anomaly",
  "phishing_url_best",
]);

function schemaFrom(value: { features?: string[] } | string[] | undefined): string[] {
  if (Array.isArray(value)) return value;
  return value?.features ?? [];
}

export function ModelLab() {
  const session = loadSession();
  const [models, setModels] = useState<BackendModel[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [schema, setSchema] = useState<string[]>([]);
  const [features, setFeatures] = useState("{}");
  const [url, setUrl] = useState("");
  const [result, setResult] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const available = useMemo(() => models.filter((model) => DIRECT_MODELS.has(model.model_id)), [models]);
  const selected = available.find((model) => model.model_id === selectedId);

  useEffect(() => {
    if (!session?.token) return;
    void listModels(session.token)
      .then((response) => {
        setModels(response.models);
        setSelectedId((current) => current || response.models.find((model) => DIRECT_MODELS.has(model.model_id))?.model_id || "");
      })
      .catch((err) => setError(String(err)));
  }, [session?.token]);

  useEffect(() => {
    if (!session?.token || !selectedId || selectedId === "phishing_url_best") {
      setSchema([]);
      return;
    }
    void getModelVersions(session.token, selectedId)
      .then((response) => {
        const fields = schemaFrom(response.versions[0]?.feature_schema);
        setSchema(fields);
        setFeatures(JSON.stringify(Object.fromEntries(fields.map((field) => [field, 0])), null, 2));
      })
      .catch((err) => setError(String(err)));
  }, [session?.token, selectedId]);

  const run = async () => {
    if (!session?.token || !selectedId) return;
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      if (selectedId === "phishing_url_best") {
        if (!url.trim()) throw new Error("Enter a URL for the backend indicator analysis.");
        setResult(await analyzeUrl(session.token, url.trim()));
      } else {
        const parsed = JSON.parse(features) as Record<string, number>;
        setResult(await predictModel(session.token, selectedId, parsed));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  if (!session?.token) {
    return <Empty title="Backend login required" icon="ledger">Sign in with the backend account to inspect registered models and run API predictions. Local demo sessions do not expose model inference.</Empty>;
  }

  return (
    <div className="stack" style={{ gap: 18 }}>
      <div className="page-head">
        <div>
          <div className="eyebrow">Validated model gateway</div>
          <h1 className="page-title">ML model lab</h1>
          <p className="page-sub">Run registered backend models with their exact stored feature schema. Values are sent to the FastAPI inference service, not scored by the browser.</p>
        </div>
        <span className="chip chip-cyan">{available.length} task models available</span>
      </div>

      <section className="card card-pad stack" style={{ gap: 12 }}>
        <div className="field">
          <span>Registered model</span>
          <select className="input" value={selectedId} onChange={(event) => { setSelectedId(event.target.value); setResult(null); }}>
            {available.map((model) => <option key={model.model_id} value={model.model_id}>{model.name} · {model.algorithm} · {model.dataset_id}</option>)}
          </select>
        </div>
        {selected?.model_id === "phishing_url_best" ? (
          <>
            <div className="field"><span>URL</span><input className="input" value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://example.com" /></div>
            <p className="tiny muted">The raw URL scanner remains local. The backend phishing classifier requires the original offline UCI feature vector, so this call returns backend URL indicators unless that vector is supplied by a separate client.</p>
          </>
        ) : (
          <div className="field">
            <span>Feature vector JSON ({schema.length} expected fields)</span>
            <textarea className="input mono" rows={10} value={features} onChange={(event) => setFeatures(event.target.value)} spellCheck={false} />
          </div>
        )}
        <button className="btn btn-primary" type="button" onClick={() => void run()} disabled={busy || !selectedId}>{busy ? "Running model…" : "Run backend inference"} <Icon name="arrow" size={14} /></button>
      </section>

      {error && <div className="auth-error">{error}</div>}
      {result !== null && <section className="card card-pad"><div className="label">Backend response</div><pre className="mono" style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", marginTop: 10, fontSize: 11 }}>{JSON.stringify(result, null, 2)}</pre></section>}
    </div>
  );
}
