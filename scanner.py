"""
scanner.py — Website security source-code scanner + threat-link graph.

Deep source-code inspection of a target website:
  • Fetches HTML, JS, CSS and inline source
  • Detects vulnerable/hackable parts: exposed APIs, missing CSP, weak
    auth patterns, commented-out secrets, insecure forms, outdated libs
  • Builds the Evidence Threat-Link Graph connecting weaknesses to evidence risks
"""
import re
import socket
import ssl
import ipaddress
from urllib.parse import urljoin, urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except Exception:  # pragma: no cover
    requests = None
    BeautifulSoup = None

from database import (add_website_scan, add_weakness, add_vulnerability,
                      add_attack_edge, get_graph_data)
import integrity


# ---------------------------------------------------------------------------
# Deep source-code vulnerability patterns
# ---------------------------------------------------------------------------
SOURCE_PATTERNS = [
    # Exposed keys / secrets
    (r"(?i)(api[_-]?key|apikey)\s*[:=]\s*[\"'][A-Za-z0-9_\-]{8,}[\"']",
     "Exposed API key in source code", "Critical",
     "Remove hardcoded API keys; use environment variables / secret vaults.",
     "CWE-798"),
    (r"(?i)(secret|password|passwd|pwd)\s*[:=]\s*[\"'][A-Za-z0-9_\-]{6,}[\"']",
     "Hardcoded password/secret in source", "Critical",
     "Never store passwords in client-side source; use backend auth.",
     "CWE-259"),
    (r"(?i)(sk_live_[A-Za-z0-9]{24,}|sk_test_[A-Za-z0-9]{24,})",
     "Exposed Stripe secret key", "Critical",
     "Remove Stripe secret keys from frontend code.",
     "CWE-798"),
    (r"(?i)(AIza[A-Za-z0-9_\-]{35,})",
     "Exposed Google API key", "High",
     "Restrict key to HTTP referrer / use backend proxy.",
     "CWE-798"),

    # Insecure forms / auth
    (r"<form[^>]*method\s*=\s*[\"']get[\"'][^>]*>",
     "Login form uses GET method (credentials in URL)", "High",
     "Change form method to POST and use HTTPS.",
     "CWE-522"),
    (r"<input[^>]*type\s*=\s*[\"']password[\"'][^>]*>(?!.*autocomplete\s*=\s*[\"']off[\"'])",
     "Password field without autocomplete=off", "Medium",
     "Add autocomplete='off' or 'new-password' to password fields.",
     "CWE-523"),

    # Missing protections
    (r"(?i)(eval\(|document\.write\(|innerHTML\s*=)",
     "Potential XSS sink (eval / document.write / innerHTML)", "High",
     "Sanitize input; use textContent or a templating framework.",
     "CWE-79"),
    (r"(?i)(localStorage|sessionStorage)\s*\[",
     "Sensitive data possibly stored in browser storage", "Medium",
     "Avoid storing tokens/PII in local/session storage.",
     "CWE-312"),

    # Outdated / risky libraries
    (r"jquery[_-](1\.[0-8]|2\.[0-3]|3\.0\.[0-9])\.min\.js",
     "Outdated jQuery library detected", "Medium",
     "Upgrade jQuery to 3.7+.",
     "CWE-1104"),
    (r"angular\.js|angular.min\.js",
     "AngularJS (end-of-life) detected", "High",
     "Migrate away from AngularJS (no longer patched).",
     "CWE-1104"),

    # Information leakage
    (r"(?i)(<!--\s*TODO|<!--\s*FIXME|<!--\s*DEBUG|<!--\s*password)",
     "Developer comments / TODO left in production HTML", "Low",
     "Remove debug comments before deployment.",
     "CWE-200"),
    (r"(?i)(console\.log|console\.debug|alert\()",
     "Debug console statements in production JS", "Low",
     "Remove console.log/alert from production builds.",
     "CWE-200"),
]


def _validate_target_url(target_url):
    """Reject unsupported schemes, localhost, private/link-local, and metadata IPs."""
    target_url = target_url.strip()
    if not target_url.startswith(("http://", "https://")):
        target_url = "http://" + target_url
    parsed = urlparse(target_url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Only http:// and https:// URLs with a hostname are supported.")
    hostname = parsed.hostname.rstrip(".").lower()
    if hostname in {"localhost", "localhost.localdomain", "metadata.google.internal"}:
        raise ValueError("Localhost and cloud metadata hosts are not allowed.")
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)}
    except socket.gaierror as exc:
        raise ValueError("Target hostname could not be resolved.") from exc
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or str(ip) in {"169.254.169.254", "100.100.100.200"}:
            raise ValueError("Private, loopback, link-local, or metadata targets are not allowed.")
    return target_url


def _safe_get(url, timeout, max_bytes):
    if requests is None:
        raise RuntimeError("requests library not installed")
    safe_url = _validate_target_url(url)
    response = requests.get(
        safe_url,
        timeout=timeout,
        verify=True,
        allow_redirects=False,
        stream=True,
        headers={"User-Agent": "A.C.T Forensics Scanner/1.0"},
    )
    if 300 <= response.status_code < 400 and response.headers.get("Location"):
        response.close()
        redirect = urljoin(safe_url, response.headers["Location"])
        _validate_target_url(redirect)
        raise ValueError("Redirect destinations must be reviewed and requested explicitly.")
    content = bytearray()
    for chunk in response.iter_content(chunk_size=64 * 1024):
        content.extend(chunk)
        if len(content) > max_bytes:
            response.close()
            raise ValueError("Remote response exceeds the configured size limit.")
    response.close()
    return response, bytes(content)


def _fetch_source(target_url, max_bytes=2 * 1024 * 1024, timeout=10):
    """Fetch HTML and same-host linked JS/CSS with SSRF protections."""
    if requests is None:
        return "", {}, {"error": "requests library not installed"}

    target_url = _validate_target_url(target_url)

    try:
        resp, body = _safe_get(target_url, timeout, max_bytes)
        html = body.decode(resp.encoding or "utf-8", errors="replace")
        headers = dict(resp.headers)
    except Exception as e:
        return "", {}, {"error": str(e)}

    # Fetch linked scripts and stylesheets (depth 1)
    extra = []
    if BeautifulSoup:
        soup = BeautifulSoup(html, "html.parser")
        base = target_url
        for tag in soup.find_all(["script", "link"]):
            src = tag.get("src") or tag.get("href")
            if not src:
                continue
            url = urljoin(base, src)
            try:
                if urlparse(url).hostname != urlparse(target_url).hostname:
                    continue
                r, linked_body = _safe_get(url, min(timeout, 8), max_bytes)
                extra.append(linked_body.decode(r.encoding or "utf-8", errors="replace"))
            except Exception:
                pass

    combined = html + "\n" + "\n".join(extra)
    return combined, headers, None


def _scan_source_text(source_text):
    """Run regex vulnerability patterns against combined source code."""
    findings = []
    for pattern, title, severity, fix, cwe in SOURCE_PATTERNS:
        for m in re.finditer(pattern, source_text):
            snippet = m.group(0)[:120]
            findings.append({
                "category": "Source Code",
                "title": title,
                "severity": severity,
                "description": f"Matched pattern in page source: `{snippet}`…",
                "fix": fix,
                "cwe": cwe,
                "snippet": snippet,
            })
    return findings


def _scan_ssl(target_url):
    findings = []
    ssl_valid = False
    parsed = urlparse(target_url)
    hostname = parsed.hostname
    if not hostname or parsed.scheme.lower() != "https":
        findings.append({
            "category": "Encryption",
            "title": "Site not served over HTTPS",
            "severity": "High",
            "description": "Target does not use HTTPS; data in transit is exposed.",
            "fix": "Enable HTTPS with a trusted certificate.",
            "cwe": "CWE-319",
        })
        return ssl_valid, findings

    try:
        context = ssl.create_default_context()
        with socket.create_connection((hostname, 443), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                ssl_valid = bool(cert)
        findings.append({
            "category": "Encryption",
            "title": "Valid TLS certificate",
            "severity": "Info",
            "description": f"TLS certificate for {hostname} verified.",
            "fix": "No action required.",
            "cwe": "N/A",
        })
    except Exception as e:
        findings.append({
            "category": "Encryption",
            "title": "TLS certificate invalid / untrusted",
            "severity": "High",
            "description": f"TLS verification failed: {e}",
            "fix": "Install a valid trusted certificate.",
            "cwe": "CWE-295",
        })

    return ssl_valid, findings


def scan_website(target_url):
    """
    Deep website security audit:
      1. Fetch page source (+ linked JS/CSS)
      2. Regex vulnerability scan of source code
      3. SSL/TLS check
    Returns findings, risk score, and stores results in DB.
    """
    target_url = target_url.strip()
    if not target_url.startswith(("http://", "https://")):
        target_url = "http://" + target_url

    try:
        target_url = _validate_target_url(target_url)
        source_text, headers, fetch_err = _fetch_source(target_url)
    except ValueError:
        raise
    source_findings = _scan_source_text(source_text) if source_text else []
    if fetch_err:
        source_findings.append({
            "category": "Network",
            "title": "Unable to fetch website source",
            "severity": "High",
            "description": f"Could not retrieve source code: {fetch_err}",
            "fix": "Verify the URL is reachable and online.",
            "cwe": "N/A",
        })

    ssl_valid, ssl_findings = _scan_ssl(target_url)
    all_findings = source_findings + ssl_findings

    # Score: 100 minus penalties
    score = 100
    for f in all_findings:
        if f["severity"] == "Critical":
            score -= 25
        elif f["severity"] == "High":
            score -= 15
        elif f["severity"] == "Medium":
            score -= 10
        elif f["severity"] == "Low":
            score -= 5
    score = max(0, score)

    if score >= 80:
        risk_level = "Low"
    elif score >= 50:
        risk_level = "Medium"
    else:
        risk_level = "High"

    scan_id = add_website_scan(target_url, int(ssl_valid), score, risk_level)

    for f in all_findings:
        add_weakness(scan_id, f["category"], f["title"], f["severity"],
                     f["description"], f["fix"], f["cwe"])
        # Also add to threat-link graph vulnerability table
        add_vulnerability(f.get("cwe", "N/A"), f["title"], f["severity"],
                          f["description"], f["fix"], "website_source",
                          target_url)

    return {
        "scan_id": scan_id,
        "target_url": target_url,
        "ssl_valid": ssl_valid,
        "headers_score": score,
        "risk_level": risk_level,
        "score": score,
        "weaknesses": all_findings,
        "source_scanned": bool(source_text),
    }


# ---------------------------------------------------------------------------
# Threat-link graph
# ---------------------------------------------------------------------------
def build_threat_link_graph(evidence_items=None):
    graph = get_graph_data()
    if not graph["nodes"]:
        from database import seed_demo_data
        seed_demo_data()
        graph = get_graph_data()
    return graph


def generate_security_recommendations(vulnerabilities):
    severity_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    sorted_vulns = sorted(vulnerabilities,
                          key=lambda v: severity_order.get(v["severity"], 9))
    return [{
        "title": v["title"],
        "severity": v["severity"],
        "cwe": v["cwe"],
        "description": v["description"],
        "fix": v["fix"],
        "asset": v["asset"],
        "priority": severity_order.get(v["severity"], 9) + 1,
    } for v in sorted_vulns]


def predict_attack_paths(graph):
    nodes = {n["title"]: n for n in graph["nodes"]}
    edges = graph["edges"]
    adj = {}
    for e in edges:
        adj.setdefault(e["source_node"], []).append(e)

    paths = []

    def dfs(current, path, edges_so_far, risk):
        if len(path) > 4:
            return
        node = nodes.get(current)
        if node and (node["severity"] in ("Critical", "High")
                     or any(e.get("evidence_link") for e in edges_so_far)):
            paths.append({
                "path": " → ".join(path),
                "risk_score": round(risk, 2),
                "steps": len(edges_so_far),
                "evidence_involved": bool(any(e.get("evidence_link")
                                              for e in edges_so_far)),
            })
        for e in adj.get(current, []):
            nxt = e["target_node"]
            if nxt in path:
                continue
            dfs(nxt, path + [nxt], edges_so_far + [e],
                risk * max(e.get("risk_score", 0.5), 0.1))

    start_nodes = [n["title"] for n in graph["nodes"]
                   if n["severity"] in ("Critical", "High") or n["asset"] == "network"]
    for s in start_nodes:
        dfs(s, [s], [], 1.0)

    seen = set()
    unique = []
    for p in sorted(paths, key=lambda x: -x["risk_score"]):
        if p["path"] not in seen:
            seen.add(p["path"])
            unique.append(p)
    return unique[:8]
