import hashlib
import hmac
import math
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import case, delete, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.login_throttle import LoginThrottle

WINDOW = timedelta(minutes=15)
ACCOUNT_LIMIT = 5
ADDRESS_LIMIT = 30


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _key(kind: str, *parts: str) -> str:
    message = repr((kind, *parts)).encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


def login_keys(email: str, address: str) -> tuple[str, str]:
    return _key("account", email.strip().lower(), address), _key("address", address)


def reset_request_keys(email: str, address: str) -> tuple[str, str]:
    return _key("reset-account", email.strip().lower(), address), _key("reset-address", address)


def verification_request_keys(email: str, address: str) -> tuple[str, str]:
    return _key("verify-account", email.strip().lower(), address), _key("verify-address", address)


def check_login(db: Session, keys: tuple[str, str]) -> None:
    now = _now()
    locks = db.execute(select(LoginThrottle.locked_until).where(
        LoginThrottle.key.in_(keys), LoginThrottle.locked_until > now
    )).scalars().all()
    if locks:
        retry = max(1, math.ceil((max(locks) - now).total_seconds()))
        raise HTTPException(status_code=429, detail="Too many failed login attempts. Try again later.",
                            headers={"Retry-After": str(retry)})


def record_failure(db: Session, keys: tuple[str, str]) -> None:
    now = _now()
    insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else postgres_insert
    table = LoginThrottle.__table__
    db.execute(delete(LoginThrottle).where(
        LoginThrottle.window_started <= now - 2 * WINDOW,
        (LoginThrottle.locked_until.is_(None)) | (LoginThrottle.locked_until <= now),
    ))
    for key, limit in zip(keys, (ACCOUNT_LIMIT, ADDRESS_LIMIT)):
        statement = insert(table).values(key=key, failures=1, window_started=now, locked_until=None)
        expired = table.c.window_started <= now - WINDOW
        count = case((expired, 1), else_=table.c.failures + 1)
        statement = statement.on_conflict_do_update(index_elements=[table.c.key], set_={
            "failures": count,
            "window_started": case((expired, now), else_=table.c.window_started),
            "locked_until": case((count >= limit, now + WINDOW), else_=None),
        })
        db.execute(statement)
    db.commit()


def clear_account_failures(db: Session, keys: tuple[str, str]) -> None:
    db.execute(delete(LoginThrottle).where(LoginThrottle.key == keys[0]))
    db.commit()
