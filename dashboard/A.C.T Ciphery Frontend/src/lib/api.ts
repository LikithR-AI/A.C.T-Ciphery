export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

export interface BackendUser {
  id: number;
  username: string;
  role: string;
}

export interface BackendSession {
  access_token: string;
  token_type: string;
  user: BackendUser;
}

export interface BackendModel {
  model_id: string;
  name: string;
  module: string;
  task: string;
  algorithm: string;
  dataset_id: string;
  dataset_version: string;
  description: string;
}

export interface BackendEvidence {
  evidence_id: string;
  original_filename: string;
  media_type: string;
  size_bytes: number;
  sha256: string;
  analysis_status: string;
  analysis_result?: Record<string, unknown> | null;
  created_at: string;
}

export interface BackendReport {
  report_id: string;
  title: string;
  download_url: string;
}

export interface BackendBankTransaction {
  id: number;
  txn_id: string;
  amount: number;
  beneficiary: string;
  account: string;
  ifsc: string;
  bank_name: string;
  status: "completed" | "pending" | "failed";
  note?: string | null;
  created_at: string;
}

export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers });
  const text = await response.text();
  let payload: unknown = null;
  try {
    payload = text ? JSON.parse(text) : null;
  } catch {
    payload = text;
  }
  if (!response.ok) {
    const body = payload as { detail?: string; error?: { message?: string } } | null;
    throw new ApiError(body?.error?.message ?? body?.detail ?? `Backend request failed (${response.status})`, response.status);
  }
  return payload as T;
}

export function loginBackend(username: string, password: string): Promise<BackendSession> {
  return request<BackendSession>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

export function registerBackend(username: string, password: string): Promise<BackendSession> {
  return request<BackendSession>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

export function listModels(token: string): Promise<{ models: BackendModel[] }> {
  return request<{ models: BackendModel[] }>("/models", {}, token);
}

export function getModelVersions(token: string, modelId: string): Promise<{ versions: Array<{ version: string; status: string; feature_schema?: { features?: string[] } | string[] }> }> {
  return request(`/models/${encodeURIComponent(modelId)}/versions`, {}, token);
}

export function uploadEvidence(token: string, file: File): Promise<BackendEvidence> {
  const form = new FormData();
  form.append("file", file);
  return request<BackendEvidence>("/evidence/upload", { method: "POST", body: form }, token);
}

export function analyzeEvidence(token: string, evidenceId: string): Promise<BackendEvidence> {
  return request<BackendEvidence>("/evidence/analyze", {
    method: "POST",
    body: JSON.stringify({ evidence_id: evidenceId }),
  }, token);
}

export function analyzeUrl(token: string, url: string): Promise<{ result: Record<string, unknown>; analysis_basis: string }> {
  return request("/cybersecurity/analyze-url", {
    method: "POST",
    body: JSON.stringify({ url }),
  }, token);
}

export function predictModel(token: string, modelId: string, features: Record<string, number>): Promise<Record<string, unknown>> {
  if (modelId === "maintenance_rul_best") {
    return request("/maintenance/rul", { method: "POST", body: JSON.stringify({ model_id: modelId, features }) }, token);
  }
  if (modelId === "maintenance_anomaly") {
    return request("/maintenance/anomaly-detection", { method: "POST", body: JSON.stringify({ features }) }, token);
  }
  if (modelId === "maintenance_failure_best" || modelId === "metropt_failure_best") {
    return request("/maintenance/predict", { method: "POST", body: JSON.stringify({ model_id: modelId, features }) }, token);
  }
  if (modelId === "transaction_fraud_best" || modelId === "transaction_anomaly") {
    return request("/cybersecurity/predict-fraud", { method: "POST", body: JSON.stringify({ model_id: modelId, features }) }, token);
  }
  throw new ApiError("This model requires a task-specific workflow.", 400);
}

export function validateIntegrity(token: string): Promise<{ valid: boolean; message: string }> {
  return request<{ valid: boolean; message: string }>("/integrity/chain/validate", {}, token);
}

export function generateBackendReport(token: string, title: string, reportType = "forensic_summary"): Promise<BackendReport> {
  return request<BackendReport>("/reports/generate", {
    method: "POST",
    body: JSON.stringify({ title, report_type: reportType }),
  }, token);
}

export async function downloadBackendReport(token: string, reportId: string): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/reports/${encodeURIComponent(reportId)}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) {
    throw new ApiError(`Backend report download failed (${response.status})`, response.status);
  }
  return response.blob();
}

export function listBankTransactions(token: string): Promise<{ transactions: BackendBankTransaction[] }> {
  return request("/bank/transactions", {}, token);
}

export function createBankTransaction(token: string, payload: Omit<BackendBankTransaction, "id" | "created_at">): Promise<{ status: string; transaction: BackendBankTransaction }> {
  return request("/bank/transactions", { method: "POST", body: JSON.stringify(payload) }, token);
}

export function updateBankTransactionStatus(token: string, txnId: string, status: BackendBankTransaction["status"]): Promise<{ status: string; transaction?: BackendBankTransaction }> {
  return request(`/bank/transactions/${encodeURIComponent(txnId)}/status`, { method: "PATCH", body: JSON.stringify({ status }) }, token);
}

export function verifyBankTransaction(token: string, payload: { txn_id: string; amount?: number; beneficiary?: string; bank_name?: string }): Promise<{ status: "ok" | "bad"; verified: boolean; summary: string; checks: Array<{ name: string; status: string; detail: string }>; transaction?: BackendBankTransaction; analysis_basis: string }> {
  return request("/bank/verify", { method: "POST", body: JSON.stringify(payload) }, token);
}

export function reportBankTransaction(token: string, txnId: string): Promise<{ status: string; message: string; alert_id: number }> {
  return request(`/bank/transactions/${encodeURIComponent(txnId)}/report`, { method: "POST" }, token);
}

export function scanWebsiteBackend(token: string, url: string): Promise<import("./types").WebsiteAudit> {
  return request("/website/scan", { method: "POST", body: JSON.stringify({ url }) }, token);
}
