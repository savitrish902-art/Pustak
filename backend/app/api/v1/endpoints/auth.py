from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import update

from app.core.config import settings
from app.core.dependencies import get_current_active_user, require_role
from app.core.security import get_password_hash, verify_password, create_access_token, password_fingerprint
from app.core.login_throttle import (login_keys, reset_request_keys, verification_request_keys,
                                     check_login, record_failure, clear_account_failures)
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.user import (UserCreate, UserLogin, UserResponse, Token, PasswordChange, ProfileUpdate,
                              PasswordResetRequest, PasswordResetConfirm, EmailVerificationConfirm)
from app.models.password_reset import PasswordReset
from app.models.email_verification import EmailVerification
from app.services.password_reset import (email_configured, create_reset, send_reset_email, token_digest, now_utc)
from app.services.email_verification import create_verification, send_verification_email
import hmac

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserCreate, request: Request, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Register a new user (Reader, Library Owner, Delivery Partner).
    Admin accounts cannot be self-registered through this public endpoint.
    Password is securely hashed with bcrypt before being saved.
    """
    # 0. Block self-registration as admin
    if user_in.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin accounts cannot be created via public registration."
        )
    if settings.REQUIRE_VERIFIED_EMAIL and not email_configured():
        raise HTTPException(status_code=503, detail="Email verification is not configured.")
    if settings.REQUIRE_VERIFIED_EMAIL:
        keys = verification_request_keys(user_in.email, request.client.host if request.client else "unknown")
        check_login(db, keys)
        record_failure(db, keys)

    # 1. Check if email already registered
    existing_user = db.query(User).filter(User.email == user_in.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )

    # 2. Hash password securely
    hashed_password = get_password_hash(user_in.password)

    # 3. Create user record
    new_user = User(
        email=user_in.email,
        hashed_password=hashed_password,
        full_name=user_in.full_name,
        phone=user_in.phone,
        role=user_in.role,
        latitude=user_in.latitude,
        longitude=user_in.longitude,
        address=user_in.address,
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    if settings.REQUIRE_VERIFIED_EMAIL:
        token = create_verification(db, new_user)
        tasks.add_task(send_verification_email, new_user.email, token)

    return new_user


def authenticate(db: Session, request: Request, email: str, password: str) -> User:
    email = email.strip().lower()
    address = request.client.host if request.client else "unknown"
    keys = login_keys(email, address)
    check_login(db, keys)
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.hashed_password):
        record_failure(db, keys)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account has been disabled.")
    if settings.REQUIRE_VERIFIED_EMAIL and user.email_verified_at is None:
        raise HTTPException(status_code=403, detail="Email verification required.")
    # Keep the exact password hash that was verified if a password changes concurrently.
    db.expunge(user)
    clear_account_failures(db, keys)
    return user


@router.post("/login", response_model=Token)
def login(login_data: UserLogin, request: Request, db: Session = Depends(get_db)):
    """
    Authenticate user via JSON credentials and issue a JWT bearer token.
    """
    user = authenticate(db, request, login_data.email, login_data.password)

    access_token = create_access_token(subject=user.id, role=user.role.value, hashed_password=user.hashed_password)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }


@router.post("/login-oauth2", response_model=dict)
def login_oauth2(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    OAuth2 compatible token login for Swagger UI documentation Authorize button.
    (Expects form data: username=email, password=password)
    """
    user = authenticate(db, request, form_data.username, form_data.password)

    access_token = create_access_token(subject=user.id, role=user.role.value, hashed_password=user.hashed_password)
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/change-password")
def change_password(data: PasswordChange, request: Request,
                    current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    verified_user = authenticate(db, request, current_user.email, data.current_password)
    if verify_password(data.new_password, verified_user.hashed_password):
        raise HTTPException(status_code=400, detail="Choose a different password.")
    result = db.execute(update(User).where(
        User.id == verified_user.id, User.hashed_password == verified_user.hashed_password
    ).values(hashed_password=get_password_hash(data.new_password)))
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Password changed concurrently. Sign in again.")
    db.commit()
    return {"message": "Password changed. Please sign in again on all devices."}


@router.post("/forgot-password")
def forgot_password(data: PasswordResetRequest, request: Request, tasks: BackgroundTasks,
                    db: Session = Depends(get_db)):
    if not email_configured():
        raise HTTPException(status_code=503, detail="Password recovery email is not configured.")
    response = {"message": "If an active account exists, a reset link will be emailed."}
    keys = reset_request_keys(data.email, request.client.host if request.client else "unknown")
    try:
        check_login(db, keys)
    except HTTPException as exc:
        if exc.status_code == 429:
            return response
        raise
    record_failure(db, keys)
    user = db.query(User).filter(User.email == data.email, User.is_active.is_(True)).first()
    if user:
        token = create_reset(db, user)
        tasks.add_task(send_reset_email, user.email, token)
    return response


@router.post("/request-email-verification")
def request_email_verification(data: PasswordResetRequest, request: Request, tasks: BackgroundTasks,
                               db: Session = Depends(get_db)):
    if not email_configured():
        raise HTTPException(status_code=503, detail="Email verification is not configured.")
    response = {"message": "If an unverified active account exists, a verification link will be emailed."}
    keys = verification_request_keys(data.email, request.client.host if request.client else "unknown")
    try:
        check_login(db, keys)
    except HTTPException as exc:
        if exc.status_code == 429:
            return response
        raise
    record_failure(db, keys)
    user = db.query(User).filter(User.email == data.email, User.is_active.is_(True), User.email_verified_at.is_(None)).first()
    if user:
        token = create_verification(db, user)
        tasks.add_task(send_verification_email, user.email, token)
    return response


@router.post("/verify-email")
def verify_email(data: EmailVerificationConfirm, db: Session = Depends(get_db)):
    now = now_utc()
    verification = db.query(EmailVerification).filter(EmailVerification.token_hash == token_digest(data.token),
        EmailVerification.used_at.is_(None), EmailVerification.expires_at > now).first()
    invalid = HTTPException(status_code=400, detail="Verification link is invalid or expired. Request a new link.")
    if not verification:
        raise invalid
    consumed = db.execute(update(EmailVerification).where(EmailVerification.id == verification.id,
        EmailVerification.used_at.is_(None), EmailVerification.expires_at > now).values(used_at=now))
    verified = db.execute(update(User).where(User.id == verification.user_id, User.is_active.is_(True),
        User.email_verified_at.is_(None)).values(email_verified_at=now))
    if consumed.rowcount != 1 or verified.rowcount != 1:
        db.rollback()
        raise invalid
    db.commit()
    return {"message": "Email verified. You can sign in now."}


@router.post("/reset-password")
def reset_password(data: PasswordResetConfirm, db: Session = Depends(get_db)):
    now = now_utc()
    reset = db.query(PasswordReset).filter(PasswordReset.token_hash == token_digest(data.token),
        PasswordReset.used_at.is_(None), PasswordReset.expires_at > now).first()
    invalid = HTTPException(status_code=400, detail="Reset link is invalid or expired. Request a new link.")
    if not reset:
        raise invalid
    user = db.query(User).filter(User.id == reset.user_id, User.is_active.is_(True)).first()
    if not user or not hmac.compare_digest(reset.password_fingerprint, password_fingerprint(user.hashed_password)):
        raise invalid
    if verify_password(data.new_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Choose a different password.")
    new_hash = get_password_hash(data.new_password)
    consumed = db.execute(update(PasswordReset).where(PasswordReset.id == reset.id,
        PasswordReset.used_at.is_(None), PasswordReset.expires_at > now).values(used_at=now))
    changed = db.execute(update(User).where(User.id == user.id, User.is_active.is_(True),
        User.hashed_password == user.hashed_password).values(hashed_password=new_hash))
    if consumed.rowcount != 1 or changed.rowcount != 1:
        db.rollback()
        raise invalid
    db.commit()
    return {"message": "Password reset. Please sign in with your new password."}


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_active_user)):
    """
    Protected endpoint: Returns the profile of the currently logged-in user.
    Requires Authorization: Bearer <token>
    """
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_profile(data: ProfileUpdate, current_user: User = Depends(get_current_active_user),
                   db: Session = Depends(get_db)):
    changes = data.model_dump(exclude_unset=True)
    if "address" in changes and changes["address"] != current_user.address and "latitude" not in changes:
        changes.update(latitude=None, longitude=None)
    for field, value in changes.items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/admin-only-test", dependencies=[Depends(require_role([UserRole.ADMIN]))])
def admin_only_test():
    """
    Protected endpoint: Only users with role ADMIN can access.
    Tests Role-Based Access Control (RBAC).
    """
    return {"message": "Welcome Admin! Role-based access control is working correctly."}
