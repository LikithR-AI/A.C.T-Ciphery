import { Icon } from "./ui";

type RecordValue = Record<string, unknown>;

function asRecord(value: unknown): RecordValue | null {
  return value && typeof value === "object" && !Array.isArray(value) ? value as RecordValue : null;
}

function text(value: unknown): string | null {
  return typeof value === "string" || typeof value === "number" || typeof value === "boolean" ? String(value) : null;
}

function label(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (character) => character.toUpperCase());
}

function percent(value: unknown): string | null {
  return typeof value === "number" ? `${(value <= 1 ? value * 100 : value).toFixed(1)}%` : null;
}

export function ReadableBackendResult({ value, title = "Analysis result" }: { value: unknown; title?: string }) {
  const root = asRecord(value) ?? {};
  const payload = asRecord(root.result) ?? root;
  const nested = asRecord(payload.result) ?? payload;
  const model = asRecord(payload.ml_prediction) ?? asRecord(nested.ml_prediction) ?? nested;
  const status = text(root.status) ?? text(payload.status) ?? text(model.status);
  const basis = text(root.analysis_basis) ?? text(payload.analysis_basis) ?? text(model.analysis_basis);
  const message = text(payload.message) ?? text(model.message);
  const modelId = text(model.model_id);
  const algorithm = text(model.algorithm);
  const predictionLabel = text(model.prediction_label);
  const probability = percent(model.positive_probability);
  const indicators = asRecord(payload.indicators) ?? asRecord(nested.indicators);
  const activeIndicators = indicators
    ? Object.entries(indicators).filter(([, item]) => item === true).map(([key]) => label(key))
    : [];

  let prediction: string | null = null;
  if (typeof model.predicted_rul === "number") prediction = `Estimated remaining useful life: ${model.predicted_rul.toFixed(1)} cycles.`;
  else if (typeof model.is_anomaly === "boolean") prediction = model.is_anomaly ? "The operating point was flagged as anomalous." : "No anomaly was detected for this operating point.";
  else if (typeof model.predicted_class === "number") prediction = model.predicted_class === 1 ? `${predictionLabel ? `${label(predictionLabel)} detected` : "A positive risk class was predicted"}${probability ? ` with ${probability} probability` : ""}.` : `${predictionLabel ? `No ${predictionLabel} detected` : "A negative risk class was predicted"}${probability ? `; estimated positive probability is ${probability}` : ""}.`;

  return (
    <div className="readable-result">
      <div className="label">{title}</div>
      <div className="row" style={{ gap: 8, marginTop: 8, flexWrap: "wrap" }}>
        <span className={`chip ${status === "predicted" || status === "completed" ? "chip-cyan" : ""}`}>{label(status ?? "completed")}</span>
        {modelId && <span className="chip">Workflow: {label(modelId)}</span>}
        {algorithm && <span className="chip">Method: {label(algorithm)}</span>}
      </div>
      {prediction && <p style={{ marginTop: 12, fontWeight: 600 }}>{prediction}</p>}
      {message && <p className="tiny muted" style={{ marginTop: 10, lineHeight: 1.6 }}>{message}</p>}
      {activeIndicators.length > 0 && (
        <div className="notice notice-risk" style={{ marginTop: 12 }}>
          <Icon name="alert" size={14} />
          <span>Backend indicators detected: {activeIndicators.join(", ")}.</span>
        </div>
      )}
      {indicators && activeIndicators.length === 0 && <p className="tiny muted" style={{ marginTop: 10 }}>The backend found no additional indicator flags.</p>}
      {basis && <p className="tiny muted" style={{ marginTop: 10 }}>Analysis basis: {basis.replaceAll("_", " ")}.</p>}
      {text(model.limitations) && <p className="tiny muted" style={{ marginTop: 10 }}>Limitation: {text(model.limitations)}</p>}
      {!prediction && !message && !activeIndicators.length && !basis && <p className="tiny muted" style={{ marginTop: 10 }}>The backend completed the analysis and stored the structured result.</p>}
    </div>
  );
}
