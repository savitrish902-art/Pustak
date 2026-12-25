from datetime import timedelta

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.core.login_throttle import verification_request_keys
from app.db.session import Base, SessionLocal, engine
from app.models.email_verification import EmailVerification
from app.models.login_throttle import LoginThrottle
from app.models.user import User
from app.services.password_reset import now_utc
from app.api.v1.endpoints import auth as auth_endpoint


def test_required_email_verification(monkeypatch):
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(settings, "REQUIRE_VERIFIED_EMAIL", True)
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.test")
    monkeypatch.setattr(settings, "SMTP_FROM", "test@example.test")
    monkeypatch.setattr(settings, "FRONTEND_BASE_URL", "http://127.0.0.1:5173")
    sent = []
    monkeypatch.setattr(auth_endpoint, "send_verification_email", lambda email, token: sent.append((email, token)))
    client = TestClient(app)
    email = "verify-test@pustak.local"
    try:
        registered = client.post("/api/v1/auth/register", json={"email": email, "password": "Password123!",
            "full_name": "Verify Test", "role": "reader"})
        assert registered.status_code == 201 and registered.json()["email_verification_required"]
        assert len(sent) == 1 and sent[0][0] == email
        assert client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"}).status_code == 403
        assert client.post("/api/v1/auth/verify-email", json={"token": sent[0][1]}).status_code == 200
        assert client.post("/api/v1/auth/verify-email", json={"token": sent[0][1]}).status_code == 400
        login = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
        assert login.status_code == 200 and login.json()["user"]["email_verified_at"]
        assert not login.json()["user"]["email_verification_required"]
        missing = client.post("/api/v1/auth/request-email-verification", json={"email": "missing-verify@pustak.local"})
        verified = client.post("/api/v1/auth/request-email-verification", json={"email": email})
        assert missing.status_code == verified.status_code == 200 and missing.json() == verified.json()
        assert len(sent) == 1
    finally:
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == email).first()
            if user:
                db.query(EmailVerification).filter(EmailVerification.user_id == user.id).delete()
                db.delete(user)
            keys = set(verification_request_keys(email, "testclient") + verification_request_keys("missing-verify@pustak.local", "testclient"))
            db.query(LoginThrottle).filter(LoginThrottle.key.in_(keys)).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()


def test_enforcement_rejects_old_unverified_sessions_and_expired_links(monkeypatch):
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(settings, "REQUIRE_VERIFIED_EMAIL", False)
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.test")
    monkeypatch.setattr(settings, "SMTP_FROM", "test@example.test")
    monkeypatch.setattr(settings, "FRONTEND_BASE_URL", "http://127.0.0.1:5173")
    sent = []
    monkeypatch.setattr(auth_endpoint, "send_verification_email", lambda email, token: sent.append(token))
    client = TestClient(app)
    email = "verify-expiry@pustak.local"
    try:
        assert client.post("/api/v1/auth/register", json={"email": email, "password": "Password123!", "full_name": "Expiry", "role": "reader"}).status_code == 201
        token = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"}).json()["access_token"]
        assert client.post("/api/v1/auth/request-email-verification", json={"email": email}).status_code == 200
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == email).first()
            db.query(EmailVerification).filter(EmailVerification.user_id == user.id).update({"expires_at": now_utc() - timedelta(minutes=1)})
            db.commit()
        finally:
            db.close()
        monkeypatch.setattr(settings, "REQUIRE_VERIFIED_EMAIL", True)
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 403
        assert client.post("/api/v1/auth/verify-email", json={"token": sent[0]}).status_code == 400
    finally:
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == email).first()
            if user:
                db.query(EmailVerification).filter(EmailVerification.user_id == user.id).delete()
                db.delete(user)
            db.query(LoginThrottle).filter(LoginThrottle.key.in_(verification_request_keys(email, "testclient"))).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()
