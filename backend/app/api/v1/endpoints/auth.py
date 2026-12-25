from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import update

from app.core.config import settings
from app.core.dependencies import get_current_active_user, require_role
from app.core.security import get_password_hash, verify_password, create_access_token
from app.core.login_throttle import login_keys, check_login, record_failure, clear_account_failures
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token, PasswordChange, ProfileUpdate

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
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
