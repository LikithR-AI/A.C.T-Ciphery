from backend.app.main import app


def test_required_api_paths_are_registered():
    paths = {route.path for route in app.routes if hasattr(route, "path")}
    required = {
        "/api/v1/health",
        "/api/v1/evidence/upload",
        "/api/v1/evidence/analyze",
        "/api/v1/evidence/verify",
        "/api/v1/maintenance/predict",
        "/api/v1/maintenance/anomaly-detection",
        "/api/v1/maintenance/rul",
        "/api/v1/cybersecurity/analyze-url",
        "/api/v1/cybersecurity/predict-fraud",
        "/api/v1/integrity/chain/validate",
        "/api/v1/training/start",
        "/api/v1/reports/generate",
        "/api/v1/reports/{report_id}",
        "/api/v1/bank/transactions",
        "/api/v1/bank/verify",
        "/api/v1/website/scan",
    }
    assert required <= paths
