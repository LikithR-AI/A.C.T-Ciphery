"""
database.py — SQLite data layer for A.C.T Forensics.

Stores users, evidence records, integrity checks, website scans,
vulnerabilities, attack-path graph data and chain-of-custody logs.
Self-contained (no external database server required).
"""
import os
import sqlite3
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "act_forensics.db")


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables if they do not exist."""
    conn = get_connection()
    c = conn.cursor()

    # Users
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'analyst',
            created_at TEXT NOT NULL
        )
    """)

    # Evidence / digital assets uploaded for forensic analysis
    c.execute("""
        CREATE TABLE IF NOT EXISTS evidence (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            evidence_id TEXT UNIQUE NOT NULL,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_type TEXT NOT NULL,
            file_size INTEGER,
            sha256 TEXT NOT NULL,
            ai_percentage REAL DEFAULT 0,
            verdict TEXT DEFAULT 'Inconclusive',
            analyst TEXT,
            uploaded_at TEXT NOT NULL
        )
    """)

    # SHA-256 integrity verification history
    # (evidence_id is stored plainly so NOT_FOUND checks can still be logged)
    c.execute("""
        CREATE TABLE IF NOT EXISTS integrity_checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            evidence_id TEXT,
            filename TEXT,
            file_hash TEXT NOT NULL,
            status TEXT NOT NULL,
            message TEXT,
            checked_at TEXT NOT NULL
        )
    """)

    # Chain-of-custody log (blockchain-style)
    c.execute("""
        CREATE TABLE IF NOT EXISTS chain_of_custody (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            block_index INTEGER NOT NULL DEFAULT 0,
            evidence_id TEXT NOT NULL,
            action TEXT NOT NULL,
            actor TEXT NOT NULL,
            evidence_hash TEXT,
            previous_hash TEXT,
            block_hash TEXT,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (evidence_id) REFERENCES evidence(evidence_id)
        )
    """)

    # Website security scan results
    c.execute("""
        CREATE TABLE IF NOT EXISTS website_scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_url TEXT NOT NULL,
            ssl_valid INTEGER DEFAULT 0,
            headers_score INTEGER DEFAULT 0,
            risk_level TEXT DEFAULT 'Unknown',
            created_at TEXT NOT NULL
        )
    """)

    # Detected weaknesses from website / network scans
    c.execute("""
        CREATE TABLE IF NOT EXISTS weaknesses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id INTEGER,
            category TEXT,
            title TEXT,
            severity TEXT,
            description TEXT,
            fix TEXT,
            cwe TEXT,
            detected_at TEXT NOT NULL,
            FOREIGN KEY (scan_id) REFERENCES website_scans(id)
        )
    """)

    # Vulnerability / attack-path nodes (for the threat-link graph)
    c.execute("""
        CREATE TABLE IF NOT EXISTS vulnerabilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cwe TEXT,
            title TEXT NOT NULL,
            severity TEXT,
            description TEXT,
            fix TEXT,
            source TEXT DEFAULT 'system',
            asset TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # Attack-path edges (links between nodes)
    c.execute("""
        CREATE TABLE IF NOT EXISTS attack_path_edges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_node TEXT NOT NULL,
            target_node TEXT NOT NULL,
            relationship TEXT,
            risk_score REAL DEFAULT 0,
            evidence_link TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # Scan reports
    c.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            generated_by TEXT,
            generated_at TEXT NOT NULL,
            file_path TEXT,
            summary TEXT
        )
    """)

    conn.commit()
    conn.close()


def _now():
    return datetime.now().isoformat()


# ---------------------------------------------------------------------------
# Evidence
# ---------------------------------------------------------------------------
def add_evidence(evidence_id, filename, file_path, file_type, file_size,
                 sha256, ai_percentage, verdict, analyst="system"):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO evidence
        (evidence_id, filename, file_path, file_type, file_size, sha256,
         ai_percentage, verdict, analyst, uploaded_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (evidence_id, filename, file_path, file_type, file_size, sha256,
          ai_percentage, verdict, analyst, _now()))
    conn.commit()
    conn.close()


def get_evidence(evidence_id=None):
    conn = get_connection()
    c = conn.cursor()
    if evidence_id:
        c.execute("SELECT * FROM evidence WHERE evidence_id = ?", (evidence_id,))
    else:
        c.execute("SELECT * FROM evidence ORDER BY uploaded_at DESC")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Integrity
# ---------------------------------------------------------------------------
def add_integrity_check(evidence_id, filename, file_hash, status, message):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO integrity_checks
        (evidence_id, filename, file_hash, status, message, checked_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (evidence_id, filename, file_hash, status, message, _now()))
    conn.commit()
    conn.close()


def get_integrity_history(limit=50):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM integrity_checks ORDER BY checked_at DESC LIMIT ?",
              (limit,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Chain of custody
# ---------------------------------------------------------------------------
def add_custody_block(evidence_id, action, actor, evidence_hash,
                      previous_hash, block_hash):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO chain_of_custody
        (evidence_id, action, actor, evidence_hash, previous_hash,
         block_hash, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (evidence_id, action, actor, evidence_hash, previous_hash,
          block_hash, _now()))
    conn.commit()
    conn.close()


def get_custody_chain(evidence_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT * FROM chain_of_custody
        WHERE evidence_id = ?
        ORDER BY id ASC
    """, (evidence_id,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Website scans & weaknesses
# ---------------------------------------------------------------------------
def add_website_scan(target_url, ssl_valid, headers_score, risk_level):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO website_scans
        (target_url, ssl_valid, headers_score, risk_level, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (target_url, ssl_valid, headers_score, risk_level, _now()))
    conn.commit()
    scan_id = c.lastrowid
    conn.close()
    return scan_id


def add_weakness(scan_id, category, title, severity, description, fix, cwe):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT id FROM weaknesses
        WHERE scan_id = ? AND title = ? AND severity = ? AND cwe = ?
    """, (scan_id, title, severity, cwe))
    if c.fetchone():
        conn.close()
        return
    c.execute("""
        INSERT INTO weaknesses
        (scan_id, category, title, severity, description, fix, cwe, detected_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (scan_id, category, title, severity, description, fix, cwe, _now()))
    conn.commit()
    conn.close()


def get_scans(limit=20):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM website_scans ORDER BY created_at DESC LIMIT ?",
              (limit,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def get_weaknesses(scan_id=None):
    conn = get_connection()
    c = conn.cursor()
    if scan_id:
        c.execute("SELECT * FROM weaknesses WHERE scan_id = ? ORDER BY id DESC",
                  (scan_id,))
    else:
        c.execute("SELECT * FROM weaknesses ORDER BY id DESC")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Vulnerabilities & attack-path graph
# ---------------------------------------------------------------------------
def add_vulnerability(cwe, title, severity, description, fix, source, asset):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT id FROM vulnerabilities
        WHERE cwe = ? AND title = ? AND source = ? AND asset = ?
    """, (cwe, title, source, asset))
    existing = c.fetchone()
    if existing:
        conn.close()
        return existing["id"]
    c.execute("""
        INSERT INTO vulnerabilities
        (cwe, title, severity, description, fix, source, asset, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (cwe, title, severity, description, fix, source, asset, _now()))
    conn.commit()
    vid = c.lastrowid
    conn.close()
    return vid


def add_attack_edge(source_node, target_node, relationship, risk_score,
                    evidence_link=""):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO attack_path_edges
        (source_node, target_node, relationship, risk_score, evidence_link, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (source_node, target_node, relationship, risk_score, evidence_link,
          _now()))
    conn.commit()
    conn.close()


def get_graph_data():
    """Return nodes + edges for the attack-path / threat-link graph."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, cwe, title, severity, description, fix, source, asset FROM vulnerabilities")
    nodes = [dict(r) for r in c.fetchall()]
    node_ids = {node["title"]: node["id"] for node in nodes}
    c.execute("SELECT source_node, target_node, relationship, risk_score, evidence_link FROM attack_path_edges")
    edges = []
    for row in c.fetchall():
        item = dict(row)
        source_id = node_ids.get(item["source_node"], item["source_node"])
        target_id = node_ids.get(item["target_node"], item["target_node"])
        if source_id not in {node["id"] for node in nodes} or target_id not in {node["id"] for node in nodes}:
            continue
        item["source_title"] = item["source_node"]
        item["target_title"] = item["target_node"]
        item["source_node"] = source_id
        item["target_node"] = target_id
        edges.append(item)
    conn.close()
    return {"nodes": nodes, "edges": edges}


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
def add_report(title, generated_by, summary, file_path):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO reports (title, generated_by, generated_at, file_path, summary)
        VALUES (?, ?, ?, ?, ?)
    """, (title, generated_by, _now(), file_path, summary))
    conn.commit()
    rid = c.lastrowid
    conn.close()
    return rid


def get_reports(limit=20):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM reports ORDER BY generated_at DESC LIMIT ?",
              (limit,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Seed demo data
# ---------------------------------------------------------------------------
def seed_demo_data():
    """Insert a small set of demo data so the hackathon demo works out of the box."""
    conn = get_connection()
    c = conn.cursor()

    # Only seed if empty
    c.execute("SELECT COUNT(*) AS n FROM vulnerabilities")
    if c.fetchone()["n"] > 0:
        conn.close()
        return

    demo_vulns = [
        ("CWE-89", "SQL Injection in login endpoint", "Critical",
         "Unsanitized user input passed directly to SQL query.",
         "Use parameterised queries / prepared statements.",
         "scanner", "web-app"),
        ("CWE-79", "Cross-Site Scripting (XSS)", "High",
         "User-controlled input reflected in HTML without encoding.",
         "Escape output and apply Content-Security-Policy headers.",
         "scanner", "web-app"),
        ("CWE-287", "Weak authentication / default credentials", "High",
         "Login panel accepts default admin:admin credentials.",
         "Enforce strong passwords and MFA; disable default accounts.",
         "scanner", "network"),
        ("CWE-310", "Missing encryption (no HTTPS / weak TLS)", "High",
         "Site serves content over plaintext HTTP; TLS 1.0 still allowed.",
         "Enforce HTTPS, disable TLS 1.0/1.1, use strong cipher suites.",
         "scanner", "network"),
        ("CWE-522", "Insufficient authentication", "Medium",
         "Admin API reachable without proper access control.",
         "Add role-based access control and authentication middleware.",
         "scanner", "api"),
    ]
    for v in demo_vulns:
        add_vulnerability(*v)

    # Attack-path edges linking vulnerabilities -> evidence risks
    demo_edges = [
        ("SQL Injection in login endpoint", "Weak authentication / default credentials",
         "Exploit path", 0.92, "login_evidence.png"),
        ("Cross-Site Scripting (XSS)", "Missing encryption (no HTTPS / weak TLS)",
         "Session hijack", 0.81, "session_capture.png"),
        ("Weak authentication / default credentials", "Insufficient authentication",
         "Privilege escalation", 0.74, "admin_evidence.docx"),
        ("Missing encryption (no HTTPS / weak TLS)", "Cross-Site Scripting (XSS)",
         "Man-in-the-middle", 0.69, "network_traffic.pcap"),
    ]
    for e in demo_edges:
        add_attack_edge(*e)

    conn.commit()
    conn.close()
