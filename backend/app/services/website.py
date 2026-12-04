"""Safe server-side website source audit adapter."""
from __future__ import annotations

from datetime import datetime, timezone

from backend.app.config import settings
from scanner import _fetch_source, _scan_source_text, _scan_ssl, _validate_target_url


def scan_website(url: str) -> dict:
    target = _validate_target_url(url)
    source, headers, fetch_error = _fetch_source(target, settings.max_scanner_response_bytes, settings.scanner_timeout_seconds)
    findings = []
    if source:
        findings.extend(_scan_source_text(source))
    if fetch_error:
        findings.append({
            "category": "Network",
            "title": "Unable to fetch website source",
            "severity": "High",
            "description": f"Could not retrieve source code: {fetch_error}",
            "fix": "Verify that the URL is reachable and review the target manually.",
            "cwe": "N/A",
            "snippet": "",
        })
    ssl_valid, ssl_findings = _scan_ssl(target)
    findings.extend(ssl_findings)
    penalty = {"Critical": 25, "High": 15, "Medium": 10, "Low": 5, "Info": 0}
    risk_score = max(0, 100 - sum(penalty.get(item["severity"], 0) for item in findings))
    grade = "Low" if risk_score >= 80 else "Medium" if risk_score >= 50 else "High"
    normalized = [
        {
            "id": f"backend-web-{index}",
            "title": item["title"],
            "severity": item["severity"].lower(),
            "category": item["category"],
            "evidence": item.get("snippet", ""),
            "detail": item.get("description", ""),
            "fix": item.get("fix", ""),
            "reference": item.get("cwe", "N/A"),
        }
        for index, item in enumerate(findings)
    ]
    header_names = ["content-security-policy", "strict-transport-security", "x-frame-options", "x-content-type-options", "referrer-policy", "permissions-policy"]
    header_rows = [
        {"name": name, "value": headers.get(name, "not inspected" if not headers else "missing"), "ok": name in headers}
        for name in header_names
    ]
    return {
        "id": f"backend-audit-{abs(hash(target))}",
        "url": target,
        "host": target.split("//", 1)[-1].split("/", 1)[0],
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "score": 100 - risk_score,
        "grade": grade,
        "plain": f"Server-side source review found {len(normalized)} finding(s) with a {grade.lower()} risk grade.",
        "via": "backend server scanner",
        "headersAvailable": bool(headers),
        "findings": normalized,
        "headers": header_rows,
        "inventory": {"Source bytes": str(len(source.encode("utf-8"))), "Source scanned": "yes" if source else "no", "TLS valid": "yes" if ssl_valid else "no", "Findings": str(len(normalized))},
        "topFixes": [item["fix"] for item in normalized if item["fix"]][:3],
    }
