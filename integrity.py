"""
integrity.py — SHA-256 file integrity + blockchain-style chain of custody.

Adapted from the EvidenceChain project. Pure Python + SQLite (no PostgreSQL
required), so it runs anywhere for the hackathon demo.
"""
import hashlib
import json
import os
from datetime import datetime

from database import get_connection, _now


def calculate_file_hash(file_path):
    """Return the SHA-256 hex digest of a file (streamed, memory-safe)."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def calculate_bytes_hash(data: bytes):
    """Return the SHA-256 hex digest of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def _latest_custody_hash(evidence_id):
    """Return the most recent evidence_hash stored for this evidence_id."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT block_hash FROM chain_of_custody
        WHERE evidence_id = ?
        ORDER BY id DESC LIMIT 1
    """, (evidence_id,))
    row = c.fetchone()
    conn.close()
    return row["block_hash"] if row else None


def _previous_chain_hash():
    """Hash of the most recent block in the whole custody chain."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT block_hash FROM chain_of_custody ORDER BY id DESC LIMIT 1")
    row = c.fetchone()
    conn.close()
    return row["block_hash"] if row else "0" * 64


def compute_block_hash(index, timestamp, evidence_id, action, actor,
                       evidence_hash, previous_hash):
    block_data = {
        "index": index,
        "timestamp": timestamp,
        "evidence_id": evidence_id,
        "action": action,
        "actor": actor,
        "evidence_hash": evidence_hash,
        "previous_hash": previous_hash,
    }
    encoded = json.dumps(block_data, sort_keys=True).encode()
    return hashlib.sha256(encoded).hexdigest()


def add_custody_block(evidence_id, action, actor, evidence_hash=None):
    """Append a new block to the chain-of-custody ledger."""
    conn = get_connection()
    c = conn.cursor()

    c.execute("SELECT COUNT(*) AS n FROM chain_of_custody")
    index = c.fetchone()["n"]

    timestamp = _now()
    previous_hash = _previous_chain_hash()

    # If no evidence_hash supplied, use the latest known hash for this evidence
    if evidence_hash is None:
        evidence_hash = _latest_custody_hash(evidence_id) or "0" * 64

    block_hash = compute_block_hash(index, timestamp, evidence_id, action,
                                    actor, evidence_hash, previous_hash)

    c.execute("""
        INSERT INTO chain_of_custody
        (block_index, evidence_id, action, actor, evidence_hash,
         previous_hash, block_hash, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (index, evidence_id, action, actor, evidence_hash,
          previous_hash, block_hash, timestamp))
    conn.commit()
    conn.close()
    return {
        "index": index,
        "timestamp": timestamp,
        "evidence_id": evidence_id,
        "action": action,
        "actor": actor,
        "evidence_hash": evidence_hash,
        "previous_hash": previous_hash,
        "block_hash": block_hash,
    }


def verify_integrity(evidence_id, uploaded_file_path):
    """
    Compare the SHA-256 of an uploaded file against the original registered
    hash. Returns a result dict: VALID / TAMPERED / NOT_FOUND.
    """
    from database import get_evidence, add_integrity_check

    uploaded_hash = calculate_file_hash(uploaded_file_path)
    filename = os.path.basename(uploaded_file_path)

    evidence_rows = get_evidence(evidence_id)
    if not evidence_rows:
        result = {
            "status": "NOT_FOUND",
            "message": "No registered record found for this Evidence ID.",
            "evidence_id": evidence_id,
            "uploaded_hash": uploaded_hash,
            "original_hash": None,
        }
        add_integrity_check(evidence_id, filename, uploaded_hash,
                            "NOT_FOUND", result["message"])
        return result

    record = evidence_rows[0]
    original_hash = record["sha256"]

    if uploaded_hash == original_hash:
        status = "VALID"
        message = ("Evidence is authentic. The uploaded file's SHA-256 hash "
                   "matches the blockchain record exactly — no tampering detected.")
    else:
        status = "TAMPERED"
        message = ("Evidence ID exists, but the uploaded file has been modified. "
                   "SHA-256 hash does NOT match the original record.")

    result = {
        "status": status,
        "message": message,
        "evidence_id": evidence_id,
        "filename": record["filename"],
        "uploaded_hash": uploaded_hash,
        "original_hash": original_hash,
        "ai_percentage": record.get("ai_percentage", 0),
        "verdict": record.get("verdict", "Inconclusive"),
    }
    add_integrity_check(evidence_id, filename, uploaded_hash, status, message)
    return result


def get_full_chain():
    """Return the complete chain-of-custody ledger for the dashboard."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM chain_of_custody ORDER BY id ASC")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def validate_chain():
    """Cryptographically validate the custody chain (hash linkage)."""
    chain = get_full_chain()
    if not chain:
        return True, "Chain is empty."
    for i, current in enumerate(chain):
        if current["block_index"] != i:
            return False, f"Block index gap at {current['block_index']} (expected {i})."
        if i == 0 and current["previous_hash"] != "0" * 64:
            return False, "Genesis block previous_hash is invalid."
        expected = compute_block_hash(
            current["block_index"], current["timestamp"], current["evidence_id"],
            current["action"], current["actor"], current["evidence_hash"],
            current["previous_hash"],
        )
        if current["block_hash"] != expected:
            return False, f"Block {current['block_index']} hash mismatch (tampered)."
        if i == 0:
            continue
        current = chain[i]
        previous = chain[i - 1]
        if current["previous_hash"] != previous["block_hash"]:
            return False, f"Block {current['block_index']} previous_hash mismatch."
    return True, "Chain is valid — all links intact."
