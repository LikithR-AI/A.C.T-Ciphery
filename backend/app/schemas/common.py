from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=120, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=12, max_length=256)
    role: str = Field(default="analyst", pattern=r"^(analyst|admin|researcher)$")


class LoginRequest(BaseModel):
    username: str
    password: str


class AnalysisRequest(BaseModel):
    evidence_id: str


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    evidence_id: str
    original_filename: str
    media_type: str
    size_bytes: int
    sha256: str
    analysis_status: str
    analysis_result: dict | None = None
    created_at: datetime


class IntegrityResponse(BaseModel):
    status: str
    evidence_id: str | None
    uploaded_sha256: str
    original_sha256: str | None = None
    message: str


class PredictionRequest(BaseModel):
    features: dict[str, float | int | str]
    model_version: str | None = None
    model_id: str | None = None
    explain: bool = False


class URLRequest(BaseModel):
    url: str = Field(min_length=4, max_length=2048)
    features: dict[str, float | int] | None = None
    explain: bool = False


class FraudRequest(BaseModel):
    features: dict[str, float | int | str]
    model_version: str | None = None
    model_id: str | None = None
    explain: bool = False


class TrainingRequest(BaseModel):
    module: str = Field(pattern=r"^(digital_evidence|digital_evidence_cnn|predictive_maintenance|predictive_maintenance_rul|cybersecurity_url|cybersecurity_fraud)$")
    dataset_id: str = Field(min_length=2, max_length=120)
    config: dict = Field(default_factory=dict)


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    job_id: str
    module: str
    dataset_id: str
    status: str
    message: str | None = None
    created_at: datetime


class ReportRequest(BaseModel):
    title: str = Field(default="A.C.T. Forensics Report", max_length=255)
    report_type: str = Field(default="forensic_summary", max_length=80)


class BankTransactionRequest(BaseModel):
    txn_id: str = Field(min_length=4, max_length=80)
    amount: int = Field(ge=0)
    beneficiary: str = Field(min_length=1, max_length=255)
    account: str = Field(default="", max_length=80)
    ifsc: str = Field(default="", max_length=40)
    bank_name: str = Field(default="", max_length=120)
    status: str = Field(default="completed", pattern=r"^(completed|pending|failed)$")
    note: str | None = Field(default=None, max_length=500)


class BankVerificationRequest(BaseModel):
    txn_id: str = Field(min_length=1, max_length=80)
    amount: int | None = Field(default=None, ge=0)
    beneficiary: str | None = Field(default=None, max_length=255)
    bank_name: str | None = Field(default=None, max_length=120)


class WebsiteScanRequest(BaseModel):
    url: str = Field(min_length=4, max_length=2048)
