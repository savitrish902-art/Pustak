import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import password_fingerprint
from app.models.password_reset import PasswordReset
from app.models.user import User
from app.services.mailer import send_email

RESET_MINUTES = 30


def now_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def email_configured() -> bool:
    url = urlsplit(settings.FRONTEND_BASE_URL)
    local = url.hostname in ("localhost", "127.0.0.1", "::1")
    return bool(settings.SMTP_HOST and settings.SMTP_FROM and url.netloc and
                not url.username and not url.password and not url.query and not url.fragment and
                (url.scheme == "https" or (local and url.scheme == "http")))


def create_reset(db: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    now = now_utc()
    db.execute(delete(PasswordReset).where(PasswordReset.expires_at <= now))
    db.add(PasswordReset(user_id=user.id, token_hash=token_digest(token),
                         password_fingerprint=password_fingerprint(user.hashed_password),
                         expires_at=now + timedelta(minutes=RESET_MINUTES)))
    db.commit()
    return token


def send_reset_email(email: str, token: str) -> None:
    link = f"{settings.FRONTEND_BASE_URL.rstrip('/')}" + f"/#reset={token}"
    send_email(email, "Reset your PUSTAK password",
               f"Use this link to reset your password within {RESET_MINUTES} minutes.\n\n{link}\n\nIf you did not request this, you can ignore this email.")
