import secrets
from datetime import timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.email_verification import EmailVerification
from app.models.user import User
from app.services.mailer import send_email
from app.services.password_reset import now_utc, token_digest

VERIFICATION_HOURS = 24


def create_verification(db: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    now = now_utc()
    db.execute(delete(EmailVerification).where(EmailVerification.expires_at <= now))
    db.add(EmailVerification(user_id=user.id, token_hash=token_digest(token),
                             expires_at=now + timedelta(hours=VERIFICATION_HOURS)))
    db.commit()
    return token


def send_verification_email(email: str, token: str) -> None:
    link = f"{settings.FRONTEND_BASE_URL.rstrip('/')}" + f"/#verify={token}"
    send_email(email, "Verify your PUSTAK email address",
               f"Verify your email address within {VERIFICATION_HOURS} hours.\n\n{link}\n\nIf you did not create a PUSTAK account, you can ignore this email.")
