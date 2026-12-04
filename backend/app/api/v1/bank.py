"""Persistent bank records and deterministic UPI verification."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.permissions import current_user, require_roles
from backend.app.database.models import BankTransaction, SecurityAlert, User
from backend.app.database.session import get_db
from backend.app.schemas.common import BankTransactionRequest, BankVerificationRequest

router = APIRouter(prefix="/bank", tags=["bank"])


def _item(txn: BankTransaction) -> dict:
    return {
        "id": txn.id,
        "txn_id": txn.txn_id,
        "amount": txn.amount,
        "beneficiary": txn.beneficiary,
        "account": txn.account,
        "ifsc": txn.ifsc,
        "bank_name": txn.bank_name,
        "status": txn.status,
        "note": txn.note,
        "created_at": txn.created_at,
    }


@router.get("/transactions")
def list_transactions(db: Session = Depends(get_db), _: User = Depends(current_user)) -> dict:
    rows = db.scalars(select(BankTransaction).order_by(BankTransaction.created_at.desc())).all()
    return {"transactions": [_item(row) for row in rows]}


@router.post("/transactions", status_code=201)
def create_transaction(
    payload: BankTransactionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "researcher")),
) -> dict:
    existing = db.scalar(select(BankTransaction).where(BankTransaction.txn_id == payload.txn_id.strip().upper()))
    if existing:
        return {"status": "exists", "transaction": _item(existing)}
    txn = BankTransaction(
        txn_id=payload.txn_id.strip().upper(),
        amount=payload.amount,
        beneficiary=payload.beneficiary.strip(),
        account=payload.account.strip(),
        ifsc=payload.ifsc.strip().upper(),
        bank_name=payload.bank_name.strip(),
        status=payload.status,
        note=payload.note,
        created_by=user.id,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return {"status": "created", "transaction": _item(txn)}


@router.patch("/transactions/{txn_id}/status")
def update_transaction_status(
    txn_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "researcher")),
) -> dict:
    txn = db.scalar(select(BankTransaction).where(BankTransaction.txn_id == txn_id.strip().upper()))
    if not txn:
        return {"status": "not_found", "message": "Transaction was not found."}
    status = payload.get("status")
    if status not in {"completed", "pending", "failed"}:
        return {"status": "invalid", "message": "Status must be completed, pending, or failed."}
    txn.status = status
    db.commit()
    db.refresh(txn)
    return {"status": "updated", "transaction": _item(txn)}


@router.post("/verify")
def verify_transaction(
    payload: BankVerificationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    txn = db.scalar(select(BankTransaction).where(BankTransaction.txn_id == payload.txn_id.strip().upper()))
    checks = []
    if not txn:
        checks.append({"name": "Bank record lookup", "status": "fail", "detail": "No matching transaction in the backend bank database."})
        return {"status": "bad", "verified": False, "summary": "Transaction was not found in the backend bank database.", "checks": checks, "analysis_basis": "backend_deterministic_record_match"}
    checks.append({"name": "Bank record lookup", "status": "pass", "detail": f"Found in {txn.bank_name or 'backend'} records."})
    amount_ok = payload.amount is None or payload.amount == txn.amount
    beneficiary_ok = not payload.beneficiary or payload.beneficiary.strip().casefold() == txn.beneficiary.casefold()
    bank_ok = not payload.bank_name or payload.bank_name.casefold() == txn.bank_name.casefold()
    checks.append({"name": "Amount match", "status": "pass" if amount_ok else "fail", "detail": f"Record amount is {txn.amount}."})
    checks.append({"name": "Beneficiary match", "status": "pass" if beneficiary_ok else "fail", "detail": f"Record beneficiary is {txn.beneficiary}."})
    checks.append({"name": "Bank match", "status": "pass" if bank_ok else "fail", "detail": f"Record bank is {txn.bank_name or 'not recorded'}."})
    status_ok = txn.status == "completed"
    checks.append({"name": "Transaction status", "status": "pass" if status_ok else "warn", "detail": f"Backend status is {txn.status}."})
    verified = amount_ok and beneficiary_ok and bank_ok and status_ok
    summary = f"Payment {'verified' if verified else 'requires review'}: {txn.txn_id}, {txn.amount}, {txn.beneficiary}, status {txn.status}."
    return {"status": "ok" if verified else "bad", "verified": verified, "summary": summary, "checks": checks, "transaction": _item(txn), "analysis_basis": "backend_deterministic_record_match", "requested_by": user.username}


@router.post("/transactions/{txn_id}/report")
def report_transaction(
    txn_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    txn = db.scalar(select(BankTransaction).where(BankTransaction.txn_id == txn_id.strip().upper()))
    alert = SecurityAlert(
        alert_type="upi_payment_review",
        severity="high",
        message=f"UPI transaction {txn_id.strip().upper()} was reported for review.",
        details={"txn_id": txn_id.strip().upper(), "bank_transaction_id": txn.id if txn else None},
        status="open",
    )
    db.add(alert)
    db.commit()
    return {"status": "reported", "alert_id": alert.id, "message": "Payment was recorded for administrator review.", "reported_by": user.username}
