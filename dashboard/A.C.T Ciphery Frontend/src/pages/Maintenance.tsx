import { useMemo, useState } from "react";
import { Icon } from "../components/ui";
import { ReadableBackendResult } from "../components/ReadableBackendResult";
import { loadSession } from "../lib/auth";
import { predictModel } from "../lib/api";

type Workflow = {
  id: string;
  label: string;
  description: string;
  features: string[];
  defaults: Record<string, number>;
};

const AI4I_FEATURES = [
  "Air temperature [K]",
  "Process temperature [K]",
  "Rotational speed [rpm]",
  "Torque [Nm]",
  "Tool wear [min]",
];

const CMAPSS_FEATURES = [
  "setting_1", "setting_2", "setting_3",
  ...Array.from({ length: 21 }, (_, index) => `sensor_${index + 1}`),
];

const METROPT_BASE = [
  "TP2", "TP3", "H1", "DV_pressure", "Reservoirs", "Oil_temperature", "Motor_current",
  "COMP", "DV_eletric", "Towers", "MPG", "LPS", "Pressure_switch", "Oil_level", "Caudal_impulses",
];
const METROPT_FEATURES = [
  ...METROPT_BASE.map((name) => `${name}__mean`),
  ...METROPT_BASE.map((name) => `${name}__std`),
  ...METROPT_BASE.map((name) => `${name}__min`),
  ...METROPT_BASE.map((name) => `${name}__max`),
];

const ai4iDefaults = {
  "Air temperature [K]": 298.1,
  "Process temperature [K]": 308.6,
  "Rotational speed [rpm]": 1551,
  "Torque [Nm]": 42.8,
  "Tool wear [min]": 0,
};

const WORKFLOWS: Workflow[] = [
  {
    id: "maintenance_failure_best",
    label: "Machine failure prediction",
    description: "Classifies the AI4I operating point as a likely failure or non-failure.",
    features: AI4I_FEATURES,
    defaults: ai4iDefaults,
  },
  {
    id: "maintenance_anomaly",
    label: "Machine anomaly detection",
    description: "Flags an unusual AI4I operating point using the registered anomaly detector.",
    features: AI4I_FEATURES,
    defaults: ai4iDefaults,
  },
  {
    id: "maintenance_rul_best",
    label: "Remaining useful life",
    description: "Estimates remaining cycles from NASA C-MAPSS settings and sensor readings.",
    features: CMAPSS_FEATURES,
    defaults: Object.fromEntries(CMAPSS_FEATURES.map((feature) => [feature, 0])),
  },
  {
    id: "metropt_failure_best",
    label: "MetroPT failure prediction",
    description: "Classifies a 15-signal MetroPT window using its mean, deviation, minimum and maximum features.",
    features: METROPT_FEATURES,
    defaults: Object.fromEntries(METROPT_FEATURES.map((feature) => [feature, 0])),
  },
];

function resultHeadline(result: Record<string, unknown>) {
  const output = (result.result ?? result) as Record<string, unknown>;
  if (typeof output.predicted_rul === "number") return `Estimated RUL: ${output.predicted_rul.toFixed(1)} cycles`;
  if (typeof output.is_anomaly === "boolean") return output.is_anomaly ? "Anomaly detected" : "No anomaly detected";
  if (typeof output.predicted_class === "number") return output.predicted_class === 1 ? "Failure risk detected" : "No failure predicted";
  return typeof output.status === "string" ? output.status : "Prediction completed";
}

export function Maintenance() {
  const [workflowId, setWorkflowId] = useState(WORKFLOWS[0].id);
  const workflow = useMemo(() => WORKFLOWS.find((item) => item.id === workflowId) ?? WORKFLOWS[0], [workflowId]);
  const [values, setValues] = useState<Record<string, number>>(workflow.defaults);
  const [jsonInput, setJsonInput] = useState("");
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const changeWorkflow = (id: string) => {
    const next = WORKFLOWS.find((item) => item.id === id) ?? WORKFLOWS[0];
    setWorkflowId(next.id);
    setValues(next.defaults);
    setJsonInput("");
    setResult(null);
    setError(null);
  };

  const updateValue = (feature: string, value: string) => {
    setValues((previous) => ({ ...previous, [feature]: value === "" ? 0 : Number(value) }));
  };

  const importJson = () => {
    try {
      const parsed = JSON.parse(jsonInput) as Record<string, unknown>;
      const next = { ...values };
      workflow.features.forEach((feature) => {
        const value = Number(parsed[feature]);
        if (Number.isFinite(value)) next[feature] = value;
      });
      setValues(next);
      setError(null);
    } catch {
      setError("Feature JSON must be an object with numeric values matching the selected workflow.");
    }
  };

  const run = async () => {
    const session = loadSession();
    if (!session?.token) {
      setError("Sign in again before running a backend maintenance analysis.");
      return;
    }
    if (workflow.features.some((feature) => !Number.isFinite(values[feature]))) {
      setError("Every feature must contain a numeric value.");
      return;
    }
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      setResult(await predictModel(session.token, workflow.id, values));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="stack" style={{ gap: 18 }}>
      <div className="page-head">
        <div>
          <div className="eyebrow">Predictive maintenance</div>
          <h1 className="page-title">Machine health workspace</h1>
          <p className="page-sub">
            Submit sensor readings to the authenticated FastAPI service. The service validates the feature schema,
            loads the registered artifact internally, records the request and returns the model-backed result.
          </p>
        </div>
        <span className="chip chip-cyan">Backend model service</span>
      </div>

      <section className="card card-pad">
        <div className="field" style={{ maxWidth: 620 }}>
          <span>Analysis workflow</span>
          <select className="input" value={workflow.id} onChange={(event) => changeWorkflow(event.target.value)}>
            {WORKFLOWS.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
          </select>
          <p className="tiny muted" style={{ lineHeight: 1.6 }}>{workflow.description}</p>
        </div>
        <div className="notice notice-info" style={{ marginTop: 14 }}>
          <Icon name="info" size={15} />
          <div>
            <b>Use measurements from the matching dataset</b>
            <p>Blank or invented values can produce a numeric answer that is not operationally meaningful. This is a research decision aid, not a maintenance guarantee.</p>
          </div>
        </div>
      </section>

      <div className="grid" style={{ gridTemplateColumns: "minmax(0, 1.5fr) minmax(280px, 0.8fr)", alignItems: "start" }}>
        <section className="card card-pad">
          <div className="row" style={{ justifyContent: "space-between", marginBottom: 14 }}>
            <div>
              <div className="card-title">Sensor and operating values</div>
              <div className="tiny muted" style={{ marginTop: 4 }}>{workflow.features.length} validated input fields</div>
            </div>
            <button className="btn btn-primary" type="button" onClick={() => void run()} disabled={busy}>
              <Icon name="spark" size={14} /> {busy ? "Analysing…" : "Run analysis"}
            </button>
          </div>
          <div className="grid-3">
            {workflow.features.map((feature) => (
              <label className="field" key={feature}>
                <span title={feature}>{feature}</span>
                <input className="input" type="number" step="any" value={values[feature] ?? 0} onChange={(event) => updateValue(feature, event.target.value)} />
              </label>
            ))}
          </div>
        </section>

        <section className="card card-pad">
          <div className="card-title">Import a measurement window</div>
          <p className="tiny muted" style={{ lineHeight: 1.6, marginTop: 6 }}>
            Optional JSON import for a row exported from your sensor pipeline. Unknown keys are ignored and required fields remain schema-checked.
          </p>
          <textarea className="textarea" style={{ minHeight: 160, marginTop: 12 }} placeholder={'{"Air temperature [K]": 298.1, ...}'} value={jsonInput} onChange={(event) => setJsonInput(event.target.value)} />
          <button className="btn btn-sm" type="button" style={{ marginTop: 10 }} onClick={importJson} disabled={!jsonInput.trim()}>Apply JSON values</button>
        </section>
      </div>

      {error && <div className="notice notice-risk"><Icon name="alert" size={15} /><div><b>Analysis could not run</b><p>{error}</p></div></div>}
      {result && (
        <section className="card card-pad">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <div>
              <div className="eyebrow">Validated service response</div>
              <h2 style={{ marginTop: 7, fontSize: 20 }}>{resultHeadline(result)}</h2>
            </div>
            <span className="chip chip-cyan">Recorded by backend</span>
          </div>
          <div style={{ marginTop: 14 }}><ReadableBackendResult value={result} title="Machine health result" /></div>
        </section>
      )}
    </div>
  );
}
