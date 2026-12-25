from datetime import timedelta

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.core.login_throttle import reset_request_keys
from app.db.session import Base, SessionLocal, engine
from app.models.login_throttle import LoginThrottle
from app.models.password_reset import PasswordReset
from app.models.user import User
from app.services.password_reset import now_utc
from app.api.v1.endpoints import auth as auth_endpoint


def test_password_recovery_is_single_use_and_revokes_sessions(monkeypatch):
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.test")
    monkeypatch.setattr(settings, "SMTP_FROM", "test@example.test")
    monkeypatch.setattr(settings, "FRONTEND_BASE_URL", "http://127.0.0.1:5173")
    sent = []
    monkeypatch.setattr(auth_endpoint, "send_reset_email", lambda email, token: sent.append((email, token)))
    client = TestClient(app)
    email = "recovery-test@pustak.local"
    unknown = "unknown-recovery@pustak.local"
    try:
        assert client.post("/api/v1/auth/register", json={"email": email, "password": "OldPassword123!",
            "full_name": "Recovery Test", "role": "reader"}).status_code == 201
        token = client.post("/api/v1/auth/login", json={"email": email, "password": "OldPassword123!"}).json()["access_token"]
        known = client.post("/api/v1/auth/forgot-password", json={"email": email})
        missing = client.post("/api/v1/auth/forgot-password", json={"email": unknown})
        assert known.status_code == missing.status_code == 200
        assert known.json() == missing.json()
        assert len(sent) == 1 and sent[0][0] == email
        reset_token = sent[0][1]
        response = client.post("/api/v1/auth/reset-password", json={"token": reset_token, "new_password": "NewPassword456!"})
        assert response.status_code == 200
        assert client.post("/api/v1/auth/reset-password", json={"token": reset_token, "new_password": "OtherPassword789!"}).status_code == 400
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
        assert client.post("/api/v1/auth/login", json={"email": email, "password": "NewPassword456!"}).status_code == 200
        client.post("/api/v1/auth/forgot-password", json={"email": email})
        expired_token = sent[-1][1]
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == email).first()
            db.query(PasswordReset).filter(PasswordReset.user_id == user.id).update({"expires_at": now_utc() - timedelta(minutes=1)})
            db.commit()
        finally:
            db.close()
        assert client.post("/api/v1/auth/reset-password", json={"token": expired_token, "new_password": "OtherPassword789!"}).status_code == 400
    finally:
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == email).first()
            if user:
                db.query(PasswordReset).filter(PasswordReset.user_id == user.id).delete()
                db.delete(user)
            keys = set(reset_request_keys(email, "testclient") + reset_request_keys(unknown, "testclient"))
            db.query(LoginThrottle).filter(LoginThrottle.key.in_(keys)).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()


def test_password_recovery_requires_email_configuration(monkeypatch):
    monkeypatch.setattr(settings, "SMTP_HOST", None)
    response = TestClient(app).post("/api/v1/auth/forgot-password", json={"email": "test@example.com"})
    assert response.status_code == 503
