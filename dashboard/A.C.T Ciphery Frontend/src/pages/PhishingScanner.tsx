import { useRef, useState } from "react";
import { extractUrlFeatures, scoreUrl } from "../lib/bank";
import { PHISHING_DEMOS } from "../lib/demos";
import { canSpeak, speak, stopSpeak } from "../lib/voice";
import { analyzeEvidence, analyzeUrl, uploadEvidence } from "../lib/api";
import { loadSession } from "../lib/auth";
import { Icon, ScoreRing } from "../components/ui";
import { ReadableBackendResult } from "../components/ReadableBackendResult";
import { analyzeImage } from "../lib/image";
import type { Analysis } from "../lib/types";

interface ImageInfo {
  name: string;
  type: string;
  size: number;
  width: number;
  height: number;
  brightness: number;
  contrast: number;
  preview: string;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function describeImage(info: ImageInfo): string {
  const orientation =
    info.width >= info.height
      ? "landscape, which usually means a desktop or browser capture"
      : "portrait, which is typical of a phone screenshot";
  const tone = info.brightness > 0.58 ? "light" : info.brightness < 0.32 ? "dark" : "mid-tone";
  const contrast =
    info.contrast > 0.2
      ? "high contrast, consistent with crisp interface text"
      : "lower contrast, consistent with a photo or a heavily compressed capture";
  return `This ${info.type.replace("image/", "").toUpperCase()} image is ${info.width}×${info.height} pixels (${orientation}), ${formatBytes(info.size)}. Its average brightness is ${Math.round(info.brightness * 100)}% (${tone}), with ${contrast}. The authenticated evidence analysis checks provenance, integrity and image manipulation risk. OCR extraction is not claimed; confirm any visible link or payment fields before verification.`;
}

export function PhishingScanner() {
  const [url, setUrl] = useState("");
  const [result, setResult] = useState<{ score: number; reasons: string[]; features: ReturnType<typeof extractUrlFeatures> } | null>(null);
  const [busy, setBusy] = useState(false);
  const [imageInfo, setImageInfo] = useState<ImageInfo | null>(null);
  const [backendResult, setBackendResult] = useState<Record<string, unknown> | null>(null);
  const [backendBusy, setBackendBusy] = useState(false);
  const [backendEvidence, setBackendEvidence] = useState<Record<string, unknown> | null>(null);
  const [backendImageBusy, setBackendImageBusy] = useState(false);
  const [imageAnalysis, setImageAnalysis] = useState<Analysis | null>(null);
  const [imageAnalysisBusy, setImageAnalysisBusy] = useState(false);
  const [imageAnalysisError, setImageAnalysisError] = useState<string | null>(null);
  const [voiceState, setVoiceState] = useState<"idle" | "speaking" | "complete" | "unavailable" | "stopped">("idle");
  const fileInput = useRef<HTMLInputElement>(null);

  const run = async (target?: string) => {
    const raw = (target ?? url).trim();
    if (target !== undefined) setUrl(raw);
    const f = extractUrlFeatures(raw);
    if (!f) { setResult(null); return; }
    setBusy(true);
    await new Promise((r) => setTimeout(r, 600));
    const { score, reasons } = scoreUrl(f);
    setResult({ score, reasons, features: f });
    const verdict = score >= 70 ? "High risk" : score >= 40 ? "Suspicious" : "Safe looking";
    speak(`URL scan complete. Verdict: ${verdict}. Risk score ${score} out of 100. ${reasons.slice(0, 3).join(". ")}.`);
    if (loadSession()?.token) void runBackendIndicators(raw);
    setBusy(false);
  };

  const readImage = (file: File) => {
    setImageAnalysis(null);
    setImageAnalysisError(null);
    setImageAnalysisBusy(true);
    const preview = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = 32;
      canvas.height = 32;
      const ctx = canvas.getContext("2d");
      if (!ctx) {
        setImageInfo({ name: file.name, type: file.type, size: file.size, width: img.width, height: img.height, brightness: 0.5, contrast: 0, preview });
        void analyzeImage(file, file.name).then(setImageAnalysis).catch((error) => setImageAnalysisError(String(error))).finally(() => setImageAnalysisBusy(false));
        return;
      }
      ctx.drawImage(img, 0, 0, 32, 32);
      const data = ctx.getImageData(0, 0, 32, 32).data;
      let sum = 0;
      let sumSq = 0;
      let count = 0;
      for (let i = 0; i < data.length; i += 4) {
        const lum = (0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2]) / 255;
        sum += lum;
        sumSq += lum * lum;
        count++;
      }
      const brightness = sum / count;
      const contrast = Math.sqrt(Math.max(0, sumSq / count - brightness * brightness));
      setImageInfo({ name: file.name, type: file.type, size: file.size, width: img.width, height: img.height, brightness, contrast, preview });
      void analyzeImage(file, file.name).then(setImageAnalysis).catch((error) => setImageAnalysisError(String(error))).finally(() => setImageAnalysisBusy(false));
    };
    img.onerror = () => {
      setImageAnalysisError("The browser could not decode this image.");
      setImageAnalysisBusy(false);
    };
    img.src = preview;
  };

  const clearImage = () => {
    if (imageInfo) URL.revokeObjectURL(imageInfo.preview);
    setImageInfo(null);
    setImageAnalysis(null);
    setImageAnalysisError(null);
    if (fileInput.current) fileInput.current.value = "";
  };

  const syncImageToBackend = async (file: File) => {
    const session = loadSession();
    if (!session?.token) return;
    setBackendImageBusy(true);
    try {
      const registered = await uploadEvidence(session.token, file);
      const analysed = await analyzeEvidence(session.token, registered.evidence_id);
      const result = analysed.analysis_result ?? {};
      setBackendEvidence({ evidence_id: registered.evidence_id, status: analysed.analysis_status, result });
      const ml = (result as { ml_prediction?: { predicted_class?: number; positive_probability?: number; status?: string } }).ml_prediction;
      const summary = ml?.status === "predicted"
        ? `Backend evidence analysis complete. The registered image model estimates ${(Number(ml.positive_probability ?? 0) * 100).toFixed(1)} percent manipulation probability.`
        : "Backend evidence analysis complete. The deterministic provenance and integrity checks are available in the evidence record.";
      speak(summary);
    } catch (err) {
      setBackendEvidence({ status: "unavailable", message: String(err) });
    } finally {
      setBackendImageBusy(false);
    }
  };

  const runBackendIndicators = async (target = url.trim()) => {
    const session = loadSession();
    if (!session?.token || !target) return;
    setBackendBusy(true);
    try {
      const response = await analyzeUrl(session.token, target);
      setBackendResult(response);
      const indicators = response.result?.indicators as Record<string, unknown> | undefined;
      const indicatorText = indicators
        ? Object.entries(indicators).filter(([, value]) => value === true).map(([key]) => key.replaceAll("_", " ")).join(", ")
        : "no additional indicator flags";
      speak(`Backend URL analysis complete. ${indicatorText || "No additional indicator flags"}.`);
    } catch (err) {
      setBackendResult({ status: "unavailable", message: String(err) });
    } finally {
      setBackendBusy(false);
    }
  };

  const verdict = result ? (result.score >= 70 ? "HIGH RISK" : result.score >= 40 ? "SUSPICIOUS" : "SAFE-LOOKING") : null;
  const tone = result ? (result.score >= 70 ? "danger" : result.score >= 40 ? "warn" : "ok") : "ok";
  const readResultAloud = () => {
    if (!result) return;
    if (!canSpeak()) {
      setVoiceState("unavailable");
      return;
    }
    const summary = result.score >= 70
      ? "This link has strong phishing indicators. Do not open it or enter credentials."
      : result.score >= 40
      ? "This link is suspicious. Verify the sender and exact domain before proceeding."
      : "No significant phishing indicators were found, but verify the sender and domain before trusting the link.";
    setVoiceState("speaking");
    void speak(`Phishing scanner result. ${verdict}. Risk score ${result.score} out of 100. ${summary} ${result.reasons.slice(0, 3).join(". ")}`)
      .then((spoken) => setVoiceState(spoken ? "complete" : "unavailable"));
  };

  return (
    <div className="stack" style={{ gap: 16 }}>
      <div className="page-head">
        <div>
          <div className="eyebrow">Phishing detection</div>
          <h1 className="page-title">Scan a suspicious link</h1>
          <p className="page-sub">Paste a URL or upload a screenshot. We analyse it offline without visiting the destination, and explain every signal.</p>
        </div>
      </div>

      <section className="card card-pad">
        <div className="row" style={{ gap: 10 }}>
          <input className="input" placeholder="https://example.com/login" value={url} onChange={(e) => setUrl(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") void run(); }} />
          <button className="btn btn-primary" onClick={() => void run()} disabled={busy || !url.trim()}>{busy ? "Scanning…" : "Analyse URL"}</button>
        </div>
        <p className="tiny muted" style={{ marginTop: 8 }}>Coverage: offline URL analysis. Destination page not fetched.</p>
        {loadSession()?.token && (
          <button className="btn btn-sm" type="button" onClick={() => void runBackendIndicators()} disabled={backendBusy || !url.trim()}>
            {backendBusy ? "Checking backend…" : "Run backend analysis"}
          </button>
        )}
        <div className="demo-strip">
          <span className="label">Link demos</span>
          {PHISHING_DEMOS.map((demo) => (
            <button
              key={demo.label}
              type="button"
              className={`btn btn-sm ${demo.kind === "good" ? "btn-ok" : "btn-danger"}`}
              title={demo.note}
              onClick={() => void run(demo.url)}
            >
              {demo.label}
            </button>
          ))}
        </div>
      </section>

      {backendResult && (
        <section className="card card-pad">
          <ReadableBackendResult value={backendResult} title="Backend URL analysis" />
          <p className="tiny muted" style={{ marginTop: 10 }}>The backend checks the raw URL safely without visiting it. The registered UCI phishing model remains available for its exact offline feature vector; this raw URL result is indicator analysis.</p>
        </section>
      )}

      <section className="card card-pad stack" style={{ gap: 12 }}>
        <div className="row" style={{ justifyContent: "space-between", gap: 12 }}>
          <div>
            <div className="card-title">Upload a screenshot for a description</div>
            <p className="tiny muted" style={{ marginTop: 4 }}>
              We describe the image, its likely origin and what to check. Paste any link visible in it above to score it.
            </p>
          </div>
          <div className="row" style={{ gap: 8 }}>
            <button className="btn btn-sm" type="button" onClick={() => fileInput.current?.click()}>
              Choose image
            </button>
            {imageInfo && (
              <button className="btn btn-sm btn-ghost" type="button" onClick={clearImage}>
                Clear
              </button>
            )}
          </div>
        </div>
        <input
          ref={fileInput}
          type="file"
          accept="image/*"
          hidden
              onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) {
              readImage(file);
              void syncImageToBackend(file);
            }
          }}
        />
        {imageInfo ? (
          <div className="phish-image">
            <img src={imageInfo.preview} alt={`Uploaded screenshot ${imageInfo.name}`} />
            <div>
              <div className="row" style={{ justifyContent: "space-between", gap: 8 }}>
                <b className="mono" style={{ fontSize: 11 }}>{imageInfo.name}</b>
                <span className="chip">{formatBytes(imageInfo.size)}</span>
              </div>
              <div className="label" style={{ marginTop: 10, marginBottom: 5 }}>Image description</div>
              <p className="tiny muted" style={{ lineHeight: 1.7 }}>{describeImage(imageInfo)}</p>
              {imageAnalysisBusy && <p className="tiny" style={{ color: "var(--cyan)", marginTop: 8 }}>Running local image-forensics analysis…</p>}
              {imageAnalysisError && <p className="tiny" style={{ color: "var(--red)", marginTop: 8 }}>{imageAnalysisError}</p>}
              {imageAnalysis && (
                <div className="card card-pad" style={{ marginTop: 12 }}>
                  <div className="row" style={{ gap: 12, alignItems: "center" }}>
                    <ScoreRing value={imageAnalysis.aiLikelihood} size={74} label="AI risk" stroke={5} />
                    <div>
                      <div className="label">Local image assessment</div>
                      <strong style={{ display: "block", marginTop: 5 }}>{imageAnalysis.verdict}</strong>
                      <p className="tiny muted" style={{ marginTop: 5, lineHeight: 1.55 }}>{imageAnalysis.plain ?? imageAnalysis.summary}</p>
                    </div>
                  </div>
                  <p className="tiny muted" style={{ marginTop: 9 }}>Confidence: {imageAnalysis.confidence}%. This detects image provenance and manipulation signals; it does not read text inside the screenshot.</p>
                </div>
              )}
              {backendImageBusy && <p className="tiny" style={{ color: "var(--cyan)", marginTop: 8 }}>Running registered backend evidence analysis…</p>}
              {backendEvidence && <div style={{ marginTop: 12 }}><ReadableBackendResult value={backendEvidence} title="Backend evidence analysis" /></div>}
            </div>
          </div>
        ) : (
          <div className="drop-strip" role="button" tabIndex={0} onClick={() => fileInput.current?.click()} onKeyDown={(e) => { if (e.key === "Enter") fileInput.current?.click(); }}>
            <span>Drop a screenshot here, or click to browse</span>
              <em>PNG · JPG · WebP · local review plus authenticated backend evidence analysis</em>
          </div>
        )}
      </section>

      {result && (
        <div className="grid-2">
          <section className={`card card-pad verdict-card tone-${tone}`}>
            <div className="verdict-head">
              <span>Risk score</span>
              <div className="row" style={{ gap: 8 }}>
                <button className="btn btn-sm" type="button" onClick={readResultAloud} title="Use your browser's speech engine to read the result aloud">
                  <Icon name="spark" size={13} /> Read aloud
                </button>
                <button className="btn btn-sm btn-ghost" type="button" onClick={() => { stopSpeak(); setVoiceState("stopped"); }}>Stop voice</button>
              </div>
            </div>
            <b style={{ display: "block", fontSize: 36, marginTop: 8 }}>{result.score}/100 {verdict}</b>
            <p className="tiny muted" style={{ marginTop: 8 }}>
              Voice: {voiceState === "speaking" ? "speaking now…" : voiceState === "complete" ? "finished" : voiceState === "unavailable" ? "not available in this browser or system" : voiceState === "stopped" ? "stopped" : "ready"}
            </p>
            <p style={{ marginTop: 6, color: "var(--muted)" }}>
              {result.score >= 70 ? "Strong phishing indicators detected; avoid interacting." : result.score >= 40 ? "Several risk indicators; verify before proceeding." : "No significant suspicious signals detected."}
            </p>
            <ul style={{ marginTop: 10, paddingLeft: 18, color: "var(--muted)", fontSize: 12.5, lineHeight: 1.7 }}>
              {result.reasons.map((r) => <li key={r}>{r}</li>)}
            </ul>
            <div style={{ marginTop: 12 }}>
              <div className="label" style={{ marginBottom: 6 }}>Why this link is {result.score >= 40 ? "unsafe" : "safe"}</div>
              <p style={{ color: "var(--muted)", fontSize: 12.5, lineHeight: 1.6 }}>
                {result.score >= 70
                  ? `This link is considered unsafe because it shows strong phishing patterns (${result.reasons.join("; ")}). Attackers commonly use these tricks to steal passwords, bank details, or personal information. Do not open the link or enter any credentials.`
                  : result.score >= 40
                  ? `This link is suspicious because it has some risky traits (${result.reasons.join("; ")}). It may be legitimate, but you should verify the sender and the exact domain before proceeding.`
                  : `This link appears safe because no significant phishing indicators were found: it uses a normal domain structure, has no suspicious keywords or impersonation signals, and does not use IP addresses or punycode tricks. Even so, always confirm the sender and domain before trusting any link.`}
              </p>
            </div>
          </section>
          <section className="card card-pad">
            <div className="card-title" style={{ marginBottom: 10 }}>Extracted features</div>
            <dl className="kv">
              {result.features && Object.entries(result.features).filter(([k]) => k !== "url" && k !== "suspiciousKeywords").map(([k, v]) => (
                <div key={k} style={{ display: "contents" }}><dt>{k}</dt><dd>{String(v)}</dd></div>
              ))}
              <dt>suspiciousKeywords</dt><dd>{result.features?.suspiciousKeywords.join(", ") || "none"}</dd>
              <dt>url</dt><dd className="mono" style={{ fontSize: 10 }}>{result.features?.url}</dd>
            </dl>
          </section>
        </div>
      )}
    </div>
  );
}
