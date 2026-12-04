"""
app.py — A.C.T Forensics v2: unified Flask backend.

Routes:
  /                  Dashboard (Identity Shield style)
  /upload            Evidence upload + AI detection
  /api/analyze       Upload + analyse file
  /api/analyze_region Region-level (portion) AI analysis
  /integrity         SHA-256 integrity verification
  /api/verify_integrity Verify file hash
  /scan              Website security source-code scanner
  /api/scan_website  Deep source-code vulnerability scan
  /graph             Threat-link graph
  /api/graph_data    Graph JSON
  /api/attack_paths  Predicted attack paths
  /report            Final forensic report
  /api/generate_report Generate report
"""
import os
import uuid
from datetime import datetime
from werkzeug.utils import secure_filename

from flask import (Flask, render_template, request, redirect, url_for,
                   flash, jsonify, send_from_directory)

from database import (init_db, add_evidence, get_evidence, seed_demo_data,
                      get_scans, get_weaknesses, get_reports, get_integrity_history,
                      get_custody_chain)
from integrity import (calculate_file_hash, add_custody_block, verify_integrity,
                       get_full_chain, validate_chain)
from forensics import analyze_file, analyze_region
import scanner

app = Flask(__name__)
app.secret_key = os.environ.get("LEGACY_FLASK_SECRET_KEY") or os.environ.get("SECRET_KEY")
if not app.secret_key:
    app.secret_key = os.urandom(32)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
REPORT_FOLDER = os.path.join(BASE_DIR, "reports")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORT_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    "png", "jpg", "jpeg", "webp", "bmp", "tiff",
    "mp4", "mov", "avi", "webm", "mkv",
    "mp3", "wav", "flac", "aac", "ogg", "m4a",
    "pdf", "docx", "doc", "txt", "rtf",
}


def allowed_file(filename):
    return "." in filename and \
        filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


init_db()
seed_demo_data()


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    evidence = get_evidence()[:6]
    scans = get_scans()[:5]
    reports = get_reports()[:5]
    integrity_hist = get_integrity_history()[:5]
    chain_valid, chain_message = validate_chain()

    total_evidence = len(get_evidence())
    high_risk = sum(1 for e in get_evidence() if e.get("ai_percentage", 0) >= 70)
    authentic = sum(1 for e in get_evidence() if e.get("ai_percentage", 0) < 45)

    return render_template("index.html",
                           evidence=evidence, scans=scans, reports=reports,
                           integrity_hist=integrity_hist,
                           chain_valid=chain_valid, chain_message=chain_message,
                           total_evidence=total_evidence,
                           high_risk=high_risk, authentic=authentic)


# ---------------------------------------------------------------------------
# Evidence upload
# ---------------------------------------------------------------------------
@app.route("/upload")
def upload():
    evidence = get_evidence()[:20]
    return render_template("upload.html", evidence=evidence)


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type"}), 400

    filename = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4().hex}_{filename}"
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
    file.save(file_path)

    try:
        file_hash = calculate_file_hash(file_path)
        file_size = os.path.getsize(file_path)
        result = analyze_file(file_path)
    except Exception as e:
        try:
            os.remove(file_path)
        except OSError:
            pass
        return jsonify({"error": "Analysis failed: " + str(e)}), 500

    ai_pct = result.get("ai_percentage", 0)
    verdict = result.get("verdict", "Inconclusive")
    evidence_id = f"ACT-{uuid.uuid4().hex[:10].upper()}"
    analyst = request.form.get("analyst", "system")

    add_evidence(evidence_id, filename, file_path,
                 result.get("media_type", "unknown"),
                 file_size, file_hash, ai_pct, verdict, analyst)
    add_custody_block(evidence_id, "REGISTERED", analyst, file_hash)

    return jsonify({
        "success": True,
        "evidence_id": evidence_id,
        "filename": filename,
        "file_type": result.get("media_type"),
        "file_size": file_size,
        "sha256": file_hash,
        "ai_percentage": ai_pct,
        "verdict": verdict,
        "confidence": result.get("confidence"),
        "declared_ai": result.get("declared_ai", False),
        "has_camera_signature": result.get("has_camera_signature", False),
        "suitable_for_decision": result.get("suitable_for_decision", True),
        "dimensions": result.get("dimensions"),
        "notes": result.get("notes", []),
        "signals": result.get("signals", {}),
        "analysis_basis": result.get("analysis_basis", "heuristic"),
        "file_url": f"/static/uploads/{unique_name}",
    })


@app.route("/api/analyze_region", methods=["POST"])
def api_analyze_region():
    evidence_id = request.form.get("evidence_id")
    x = float(request.form.get("x", 0))
    y = float(request.form.get("y", 0))
    w = float(request.form.get("w", 150))
    h = float(request.form.get("h", 150))

    rows = get_evidence(evidence_id)
    if not rows:
        return jsonify({"error": "Evidence not found"}), 404
    record = rows[0]
    if record["file_type"] != "image":
        return jsonify({"error": "Region analysis only supports images"}), 400
    file_path = record["file_path"]
    if not os.path.exists(file_path):
        return jsonify({"error": "Original image file missing"}), 404

    from PIL import Image
    with Image.open(file_path) as pil_image:
        pil_image.load()
        with open(file_path, "rb") as f:
            raw_bytes = f.read()
        result = analyze_region(pil_image, raw_bytes, x, y, w, h)

    add_custody_block(evidence_id, "REGION_INSPECTED",
                      request.form.get("analyst", "system"),
                      record["sha256"])

    return jsonify({
        "evidence_id": evidence_id,
        "region": result.get("region"),
        "ai_percentage": result.get("ai_percentage"),
        "verdict": result.get("verdict"),
        "confidence": result.get("confidence"),
        "notes": result.get("notes", []),
    })


# ---------------------------------------------------------------------------
# Integrity
# ---------------------------------------------------------------------------
@app.route("/integrity")
def integrity_page():
    evidence = get_evidence()
    chain = get_full_chain()[:20]
    return render_template("integrity.html", evidence=evidence, chain=chain)


@app.route("/api/verify_integrity", methods=["POST"])
def api_verify_integrity():
    evidence_id = request.form.get("evidence_id", "").strip()
    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    tmp_name = f"verify_{uuid.uuid4().hex}_{secure_filename(file.filename)}"
    tmp_path = os.path.join(app.config["UPLOAD_FOLDER"], tmp_name)
    file.save(tmp_path)

    try:
        result = verify_integrity(evidence_id, tmp_path)
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass

    if evidence_id and result["status"] in ("VALID", "TAMPERED"):
        add_custody_block(evidence_id, "VERIFIED",
                          request.form.get("analyst", "system"),
                          result.get("uploaded_hash"))

    return jsonify(result)


# ---------------------------------------------------------------------------
# Website security scan
# ---------------------------------------------------------------------------
@app.route("/scan")
def scan_page():
    scans = get_scans()[:20]
    return render_template("scan.html", scans=scans)


@app.route("/api/scan_website", methods=["POST"])
def api_scan_website():
    target_url = request.form.get("target_url", "").strip()
    analyst = request.form.get("analyst", "system")
    if not target_url:
        return jsonify({"error": "No target URL provided"}), 400

    try:
        result = scanner.scan_website(target_url)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(result)


# ---------------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------------
@app.route("/graph")
def graph_page():
    return render_template("graph.html")


@app.route("/api/graph_data")
def api_graph_data():
    return jsonify(scanner.build_threat_link_graph())


@app.route("/api/attack_paths")
def api_attack_paths():
    graph = scanner.build_threat_link_graph()
    return jsonify({"paths": scanner.predict_attack_paths(graph)})


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
@app.route("/report")
def report_page():
    reports = get_reports()[:20]
    return render_template("report.html", reports=reports)


@app.route("/api/generate_report", methods=["POST"])
def api_generate_report():
    title = request.form.get("title", "A.C.T Forensics Report")
    generated_by = request.form.get("generated_by", "system")

    evidence = get_evidence()
    scans = get_scans()
    weaknesses = get_weaknesses()
    graph = scanner.build_threat_link_graph()
    paths = scanner.predict_attack_paths(graph)
    chain_valid, _ = validate_chain()

    total_evidence = len(evidence)
    high_risk_evidence = sum(1 for e in evidence if e.get("ai_percentage", 0) >= 70)
    tampered = sum(1 for i in get_integrity_history()[:100] if i["status"] == "TAMPERED")

    summary = (f"Analysed {total_evidence} evidence items; "
               f"{high_risk_evidence} high AI-risk; "
               f"{tampered} integrity failures; "
               f"{len(scans)} website scans; "
               f"{len(weaknesses)} source-code weaknesses found; "
               f"chain valid: {chain_valid}.")

    report_file = os.path.join(REPORT_FOLDER,
                               f"report_{uuid.uuid4().hex[:8]}.txt")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write("A.C.T FORENSICS — FINAL FORENSIC REPORT\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Title: {title}\n")
        f.write(f"Generated by: {generated_by}\n")
        f.write(f"Generated at: {datetime.now().isoformat()}\n\n")
        f.write("-" * 60 + "\nSUMMARY\n" + "-" * 60 + "\n")
        f.write(summary + "\n\n")
        f.write("-" * 60 + "\nEVIDENCE ANALYSIS\n" + "-" * 60 + "\n")
        for e in evidence:
            f.write(f"[{e['evidence_id']}] {e['filename']} "
                    f"({e['file_type']}) — AI risk: {e['ai_percentage']}% "
                    f"— {e['verdict']} — SHA-256: {e['sha256'][:16]}...\n")
        f.write("\n" + "-" * 60 + "\nWEAKNESSES & FIXES\n" + "-" * 60 + "\n")
        for w in weaknesses:
            f.write(f"[{w['severity']}] {w['title']} ({w['category']})\n")
            f.write(f"   Fix: {w['fix']}\n\n")
        f.write("-" * 60 + "\nPREDICTED ATTACK PATHS\n" + "-" * 60 + "\n")
        for p in paths:
            f.write(f"Risk {p['risk_score']}: {p['path']}\n")
        f.write("\n" + "=" * 60 + "\nEND OF REPORT\n")

    from database import add_report
    rid = add_report(title, generated_by, summary, report_file)

    return jsonify({
        "success": True,
        "report_id": rid,
        "title": title,
        "summary": summary,
        "download_url": f"/reports/{os.path.basename(report_file)}",
    })


@app.route("/reports/<filename>")
def download_report(filename):
    return send_from_directory(REPORT_FOLDER, filename, as_attachment=True)


if __name__ == "__main__":
    import webbrowser
    from threading import Timer

    def open_browser():
        webbrowser.open_new("http://127.0.0.1:5000")

    Timer(1.5, open_browser).start()
    print("=" * 60)
    print("A.C.T Forensics starting at http://127.0.0.1:5000")
    print("=" * 60)
    app.run(debug=False, use_reloader=False)
