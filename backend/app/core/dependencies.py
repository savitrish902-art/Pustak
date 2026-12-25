from typing import Generator, List
import hmac
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import password_fingerprint
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.user import TokenPayload

# OAuth2 scheme: Tells Swagger and FastAPI where to find the bearer token in incoming requests
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login-oauth2"
)


def get_current_user(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
) -> User:
    """
    Decodes the Bearer JWT token from the Authorization header,
    validates the signature and expiration, and fetches the User from the database.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials or token expired",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        token_data = TokenPayload(sub=user_id, role=payload.get("role"))
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.id == token_data.sub).first()
    fingerprint = payload.get("pwd")
    if user is None or not isinstance(fingerprint, str) or not hmac.compare_digest(fingerprint, password_fingerprint(user.hashed_password)):
        raise credentials_exception
    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Verifies that the authenticated user account is active.
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account"
        )
    if settings.REQUIRE_VERIFIED_EMAIL and current_user.email_verified_at is None:
        raise HTTPException(status_code=403, detail="Email verification required.")
    return current_user


def require_role(allowed_roles: List[UserRole]):
    """
    Factory dependency for Role-Based Access Control (RBAC).
    Usage: Depends(require_role([UserRole.ADMIN, UserRole.LIBRARY_OWNER]))
    """
    def role_checker(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation not permitted. Required role: {[r.value for r in allowed_roles]}"
            )
        return current_user
    return role_checker
