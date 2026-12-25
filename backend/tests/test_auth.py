import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import SessionLocal, Base, engine
from app.models.user import User, UserRole
from app.core.security import get_password_hash
from app.core.login_throttle import login_keys
from app.models.login_throttle import LoginThrottle

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    # Clean up test users
    db = SessionLocal()
    db.query(User).filter(User.email.in_([
        "new_reader@pustak.local",
        "library_admin@pustak.local"
    ])).delete(synchronize_session=False)
    db.commit()
    db.close()


def test_register_new_reader():
    """Test registering a new reader account."""
    payload = {
        "email": "new_reader@pustak.local",
        "password": "StrongPassword123!",
        "full_name": "Rohan Verma",
        "phone": "+919876543211",
        "role": "reader",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "address": "Connaught Place, New Delhi"
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "new_reader@pustak.local"
    assert data["full_name"] == "Rohan Verma"
    assert data["role"] == "reader"
    assert "id" in data
    assert "password" not in data  # CRITICAL: Plain password must never be exposed
    assert "hashed_password" not in data


def test_register_duplicate_email():
    """Test that registering an existing email fails with 400 Bad Request."""
    payload = {
        "email": "new_reader@pustak.local",
        "password": "AnotherPassword456!",
        "full_name": "Duplicate User",
        "role": "reader"
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_login_success():
    """Test login with correct credentials returns a valid JWT token."""
    login_data = {
        "email": "new_reader@pustak.local",
        "password": "StrongPassword123!"
    }
    response = client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "new_reader@pustak.local"


def test_login_invalid_password():
    """Test login with incorrect password fails with 401 Unauthorized."""
    login_data = {
        "email": "new_reader@pustak.local",
        "password": "WrongPassword!"
    }
    response = client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 401
    assert "Incorrect email or password" in response.json()["detail"]


def test_get_current_user_profile():
    """Test accessing protected /me endpoint with JWT bearer token."""
    # 1. Log in to get token
    login_response = client.post("/api/v1/auth/login", json={
        "email": "new_reader@pustak.local",
        "password": "StrongPassword123!"
    })
    token = login_response.json()["access_token"]

    # 2. Call /me with header
    headers = {"Authorization": f"Bearer {token}"}
    me_response = client.get("/api/v1/auth/me", headers=headers)
    assert me_response.status_code == 200
    data = me_response.json()
    assert data["email"] == "new_reader@pustak.local"
    assert data["role"] == "reader"


def test_get_me_unauthorized():
    """Test accessing /me without token fails with 401."""
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_role_based_access_control():
    """Test that Reader cannot access Admin-only endpoint (403 Forbidden)."""
    # Reader token
    login_response = client.post("/api/v1/auth/login", json={
        "email": "new_reader@pustak.local",
        "password": "StrongPassword123!"
    })
    reader_token = login_response.json()["access_token"]

    # Reader tries to access admin endpoint
    response = client.get("/api/v1/auth/admin-only-test", headers={"Authorization": f"Bearer {reader_token}"})
    assert response.status_code == 403
    assert "Required role: ['admin']" in response.json()["detail"]

    # Public registration must block creating an Admin account
    blocked_admin_resp = client.post("/api/v1/auth/register", json={
        "email": "library_admin@pustak.local",
        "password": "AdminPassword123!",
        "full_name": "Platform Admin",
        "role": "admin"
    })
    assert blocked_admin_resp.status_code == 403
    assert "Admin accounts cannot be created" in blocked_admin_resp.json()["detail"]

    # Create an Admin user directly in DB (as admins should be seeded/created internally)
    db = SessionLocal()
    try:
        admin_user = User(
            email="library_admin@pustak.local",
            hashed_password=get_password_hash("AdminPassword123!"),
            full_name="Platform Admin",
            role=UserRole.ADMIN,
            is_active=True,
        )
        db.add(admin_user)
        db.commit()
    finally:
        db.close()
    admin_login = client.post("/api/v1/auth/login", json={
        "email": "library_admin@pustak.local",
        "password": "AdminPassword123!"
    })
    admin_token = admin_login.json()["access_token"]

    # Admin accesses admin endpoint
    admin_response = client.get("/api/v1/auth/admin-only-test", headers={"Authorization": f"Bearer {admin_token}"})
    assert admin_response.status_code == 200
    assert "Welcome Admin" in admin_response.json()["message"]


def test_login_throttle_shared_between_endpoints():
    email = "throttle-test@pustak.local"
    try:
        for attempt in range(5):
            if attempt % 2:
                response = client.post("/api/v1/auth/login-oauth2", data={"username": email, "password": "wrong"})
            else:
                response = client.post("/api/v1/auth/login", json={"email": email.upper(), "password": "wrong"})
            assert response.status_code == 401
        response = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong"})
        assert response.status_code == 429
        assert int(response.headers["Retry-After"]) > 0
        assert client.post("/api/v1/auth/login-oauth2", data={"username": email, "password": "wrong"}).status_code == 429
    finally:
        db = SessionLocal()
        try:
            db.query(LoginThrottle).filter(LoginThrottle.key.in_(login_keys(email, "testclient"))).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()


def test_password_change_revokes_existing_tokens():
    email = "password-change-test@pustak.local"
    old_password = "OldPassword123!"
    new_password = "NewPassword456!"
    try:
        assert client.post("/api/v1/auth/register", json={
            "email": email, "password": old_password, "full_name": "Password Test", "role": "reader"
        }).status_code == 201
        login = client.post("/api/v1/auth/login", json={"email": email, "password": old_password})
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        assert client.post("/api/v1/auth/change-password", headers=headers, json={
            "current_password": "WrongPassword!", "new_password": new_password
        }).status_code == 401
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
        assert client.post("/api/v1/auth/change-password", headers=headers, json={
            "current_password": old_password, "new_password": new_password
        }).status_code == 200
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
        assert client.post("/api/v1/auth/login", json={"email": email, "password": old_password}).status_code == 401
        assert client.post("/api/v1/auth/login", json={"email": email, "password": new_password}).status_code == 200
    finally:
        db = SessionLocal()
        try:
            db.query(User).filter(User.email == email).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()


def test_registration_rejects_bcrypt_truncation():
    response = client.post("/api/v1/auth/register", json={
        "email": "long-password@pustak.local", "password": "é" * 37,
        "full_name": "Long Password", "role": "reader"
    })
    assert response.status_code == 422


def test_profile_update_validates_and_preserves_identity():
    email = "profile-test@pustak.local"
    try:
        assert client.post("/api/v1/auth/register", json={
            "email": email, "password": "ProfilePassword123!", "full_name": "Profile Test", "role": "reader"
        }).status_code == 201
        token = client.post("/api/v1/auth/login", json={"email": email, "password": "ProfilePassword123!"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        endpoint = "/api/v1/auth/me"
        assert client.patch(endpoint, json={"full_name": "Unauthorized"}).status_code == 401
        assert client.patch(endpoint, headers=headers, json={"role": "admin"}).status_code == 422
        assert client.patch(endpoint, headers=headers, json={"latitude": 91, "longitude": 0}).status_code == 422
        assert client.patch(endpoint, headers=headers, json={"latitude": 10}).status_code == 422
        assert client.patch(endpoint, headers=headers, json={"full_name": "   "}).status_code == 422
        response = client.patch(endpoint, headers=headers, json={
            "full_name": " Updated Name ", "phone": "+919876543210", "address": "First address",
            "latitude": 0, "longitude": 0
        })
        assert response.status_code == 200
        assert response.json()["full_name"] == "Updated Name"
        assert response.json()["latitude"] == 0
        assert client.get(endpoint, headers=headers).json()["role"] == "reader"
        response = client.patch(endpoint, headers=headers, json={"address": "Second address"})
        assert response.json()["latitude"] is None
        assert response.json()["longitude"] is None
        assert client.patch(endpoint, headers=headers, json={"phone": None}).json()["phone"] is None
    finally:
        db = SessionLocal()
        try:
            db.query(User).filter(User.email == email).delete(synchronize_session=False)
            db.commit()
        finally:
            db.close()
