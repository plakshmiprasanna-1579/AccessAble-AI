"""Flask API for AccessAble AI."""

import os
import sys
import uuid
from pathlib import Path
from functools import wraps

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
from flask import Flask, request, jsonify, session, send_file, send_from_directory
from flask_cors import CORS

load_dotenv(PROJECT_ROOT / ".env")  # Loads local configuration at runtime; never bundled with releases.
from backend.config import Config

from scanner.accessibility_scanner import scan_website
from scanner.unified_issue_engine import analyze_unified_issues
from scanner.url_validator import is_safe_url
from ai_engine.ai_assistant import analyze_website_issues
from ai_engine.fix_generator import generate_fixes
from database.db import (
    create_table, save_scan, get_scan_history, get_scan_comparison,
    register_user, verify_user, get_user
)
from reports.pdf_generator import generate_pdf_report

app = Flask(__name__)
app.config.from_object(Config)

CORS(
    app,
    origins=["http://127.0.0.1:5501", "http://localhost:5501"],
    supports_credentials=True,
)

REPORT_FOLDER = PROJECT_ROOT / "reports" / "generated"
REPORT_FOLDER.mkdir(parents=True, exist_ok=True)
create_table()


def _json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Please login to access this feature."}), 401
        return function(*args, **kwargs)
    return wrapper


def _validated_issues(data):
    issues = data.get("issues")
    if not isinstance(issues, list):
        return None, (jsonify({"error": "Issues must be provided as a list."}), 400)
    if len(issues) > 30:
        return None, (jsonify({"error": "Please process no more than 30 issues per AI request."}), 400)
    if any(not isinstance(issue, dict) for issue in issues):
        return None, (jsonify({"error": "Each issue must be a valid object."}), 400)
    return issues, None


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify({"error": "The request is too large. Reduce the submitted content and try again."}), 413


@app.get("/")
def home():
    return send_from_directory(str(PROJECT_ROOT / "frontend"), "index.html")


@app.get("/<path:filename>")
def frontend_assets(filename):
    return send_from_directory(str(PROJECT_ROOT / "frontend"), filename)


@app.get("/api/health")
def health():
    return jsonify({"status": "healthy", "service": "AccessAble AI API"})


@app.post("/api/register")
def register():
    data = _json_body()
    name = data.get("name", "")
    email = data.get("email", "")
    password = data.get("password", "")
    if not all(isinstance(value, str) for value in (name, email, password)):
        return jsonify({"error": "Name, email and password must be text."}), 400
    name, email = name.strip(), email.strip().lower()
    if not name or not email or not password:
        return jsonify({"error": "All fields are required."}), 400
    if len(name) > 100 or len(email) > 254:
        return jsonify({"error": "Name or email is too long."}), 400
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        return jsonify({"error": "Enter a valid email address."}), 400
    if len(password) < 8 or len(password) > 256:
        return jsonify({"error": "Password must contain 8 to 256 characters."}), 400
    result = register_user(name, email, password)
    if not result["success"]:
        return jsonify({"error": result["message"]}), 409
    return jsonify({"message": "Registration successful. Please login."}), 201


@app.post("/api/login")
def login():
    data = _json_body()
    email, password = data.get("email", ""), data.get("password", "")
    if not isinstance(email, str) or not isinstance(password, str) or not email.strip() or not password:
        return jsonify({"error": "Email and password are required."}), 400
    user = verify_user(email.strip().lower(), password)
    if not user:
        return jsonify({"error": "Invalid email or password."}), 401
    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return jsonify({"message": "Login successful.", "user": {"id": user["id"], "name": user["name"], "email": user["email"]}})


@app.get("/api/me")
@login_required
def current_user():
    user = get_user(session["user_id"])
    if not user:
        session.clear()
        return jsonify({"authenticated": False}), 401
    return jsonify({"authenticated": True, "user": user, "name": user["name"]})


@app.post("/api/logout")
@login_required
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully."})


@app.post("/api/scan")
@login_required
def scan():
    data = _json_body()
    url = data.get("url", "")
    if not isinstance(url, str) or not url.strip():
        return jsonify({"error": "Website URL is required."}), 400
    url = url.strip()
    if not is_safe_url(url):
        return jsonify({"error": "This URL is invalid or does not resolve to a public website."}), 400

    try:
        scan_results = scan_website(url)
        analyzed = analyze_unified_issues(scan_results)
        final_url = scan_results.get("url", url)
        save_scan(final_url, analyzed["total_issues"], analyzed["score"], user_id=session["user_id"])
        return jsonify({
            "url": final_url,
            "total_issues": analyzed["total_issues"],
            "severity_summary": analyzed["severity_summary"],
            "issues": analyzed["issues"],
            "score": analyzed["score"],
            "status": analyzed["status"],
            "score_type": analyzed["score_type"],
            "score_disclaimer": "Application-generated heuristic estimate; not an official WCAG conformance score.",
            "axe_violations": scan_results.get("total_violations", 0),
            "custom_issues": scan_results.get("total_custom_issues", 0),
            "passed_checks": scan_results.get("passes", 0),
            "incomplete_checks": scan_results.get("incomplete", 0),
            "inapplicable_checks": scan_results.get("inapplicable", 0),
        })
    except Exception:
        app.logger.exception("Website scan failed")
        return jsonify({"error": "The scan could not be completed. Check that the website is reachable and try again."}), 500


@app.post("/api/ai-explain")
@login_required
def ai_explain():
    issues, error_response = _validated_issues(_json_body())
    if error_response:
        return error_response
    return jsonify({"explanations": analyze_website_issues(issues)})


@app.post("/api/generate-fixes")
@login_required
def fixes():
    issues, error_response = _validated_issues(_json_body())
    if error_response:
        return error_response
    return jsonify({"fixes": generate_fixes(issues)})


@app.get("/api/history")
@login_required
def history():
    records = get_scan_history(user_id=session["user_id"])
    return jsonify({"history": records})


@app.post("/api/compare")
@login_required
def compare_scans():
    data = _json_body()
    website_url = data.get("url", "")
    if not isinstance(website_url, str) or not website_url.strip():
        return jsonify({"error": "Website URL is required."}), 400
    result = get_scan_comparison(website_url.strip(), user_id=session["user_id"])
    if not result["success"]:
        return jsonify(result), 404
    return jsonify(result)


def create_report_file(data):
    if not isinstance(data, dict) or not data:
        raise ValueError("Scan data is required to generate a report.")
    report_path = REPORT_FOLDER / f"AccessAble_AI_Report_{uuid.uuid4().hex}.pdf"
    generate_pdf_report(data, report_path)
    if not report_path.exists() or report_path.stat().st_size == 0:
        raise FileNotFoundError("PDF report was not created.")
    return report_path


@app.post("/api/report")
@login_required
def report():
    try:
        output_path = create_report_file(_json_body())
        filename = output_path.name
        output_path.unlink(missing_ok=True)
        return jsonify({"message": "PDF report generated successfully.", "filename": filename})
    except Exception:
        app.logger.exception("PDF generation failed")
        return jsonify({"error": "The PDF report could not be generated."}), 500


@app.post("/api/report/download")
@login_required
def download_report():
    try:
        output_path = create_report_file(_json_body())
        response = send_file(
            output_path,
            as_attachment=True,
            download_name="AccessAble_AI_Report.pdf",
            mimetype="application/pdf",
            max_age=0,
        )
        response.call_on_close(lambda: output_path.unlink(missing_ok=True))
        return response
    except Exception:
        app.logger.exception("PDF download failed")
        return jsonify({"error": "The PDF report could not be generated."}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=os.getenv("FLASK_DEBUG") == "1")
