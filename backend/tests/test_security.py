from dataclasses import replace

from backend.app.core import security


def test_password_hash_round_trip():
    encoded = security.hash_password("correct-horse-battery-staple")
    assert encoded != "correct-horse-battery-staple"
    assert security.verify_password("correct-horse-battery-staple", encoded)
    assert not security.verify_password("wrong-password", encoded)


def test_signed_token_round_trip(monkeypatch):
    monkeypatch.setattr(security, "settings", replace(security.settings, secret_key="unit-test-secret"))
    token = security.issue_token(7, "analyst", "analyst")
    assert security.decode_token(token)["sub"] == 7


def test_tampered_token_rejected(monkeypatch):
    monkeypatch.setattr(security, "settings", replace(security.settings, secret_key="unit-test-secret"))
    token = security.issue_token(7, "analyst", "analyst")
    from backend.app.core.exceptions import AppError

    try:
        security.decode_token(token + "x")
    except AppError as exc:
        assert exc.status_code == 401
    else:
        raise AssertionError("tampered token was accepted")
