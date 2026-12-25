import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import SessionLocal, Base, engine
from app.models.user import User, UserRole
from app.core.security import get_password_hash
from app.models.library import Library

client = TestClient(app)


def cleanup():
    """Clean up test users and libraries to ensure test isolation."""
    db = SessionLocal()
    try:
        db.query(Library).filter(Library.name.in_([
            "Connaught Place Central Library",
            "Noida Sector 62 Library"
        ])).delete()
        db.query(User).filter(User.email.in_([
            "lib_owner_1@pustak.local",
            "lib_reader_1@pustak.local"
            , "review_admin@pustak.local"
        ])).delete()
        db.commit()
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    cleanup()  # Clean before
    yield
    cleanup()  # Clean after


def test_library_crud_and_nearby_search():
    """
    Comprehensive test for:
    1. Registering a Library Owner and Reader
    2. RBAC check (Reader cannot create library)
    3. Library creation by Library Owner
    4. Reading & updating my library
    5. Geolocation nearby discovery with Haversine distance
    """
    # 1. Register a Library Owner
    owner_reg = client.post("/api/v1/auth/register", json={
        "email": "lib_owner_1@pustak.local",
        "password": "Password123!",
        "full_name": "Suresh Gupta",
        "role": "library_owner"
    })
    assert owner_reg.status_code == 201

    owner_login = client.post("/api/v1/auth/login", json={
        "email": "lib_owner_1@pustak.local",
        "password": "Password123!"
    })
    assert owner_login.status_code == 200
    owner_token = owner_login.json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # 2. Register a Reader
    reader_reg = client.post("/api/v1/auth/register", json={
        "email": "lib_reader_1@pustak.local",
        "password": "Password123!",
        "full_name": "Ananya Sen",
        "role": "reader"
    })
    assert reader_reg.status_code == 201

    reader_login = client.post("/api/v1/auth/login", json={
        "email": "lib_reader_1@pustak.local",
        "password": "Password123!"
    })
    reader_token = reader_login.json()["access_token"]
    reader_headers = {"Authorization": f"Bearer {reader_token}"}

    # 3. RBAC Check: Reader tries to register a library -> 403 Forbidden
    forbidden_resp = client.post("/api/v1/libraries/", json={
        "name": "Unauthorized Library",
        "address": "Some Street",
        "latitude": 28.6139,
        "longitude": 77.2090
    }, headers=reader_headers)
    assert forbidden_resp.status_code == 403

    # 4. Library Owner registers library in Connaught Place, New Delhi (28.6315, 77.2167)
    lib_payload = {
        "name": "Connaught Place Central Library",
        "address": "Block B, Inner Circle, CP, New Delhi",
        "phone": "+911123456789",
        "latitude": 28.6315,
        "longitude": 77.2167
    }
    create_resp = client.post("/api/v1/libraries/", json=lib_payload, headers=owner_headers)
    assert create_resp.status_code == 201
    lib_data = create_resp.json()
    assert lib_data["name"] == "Connaught Place Central Library"
    assert lib_data["status"] == "pending"
    library_id = lib_data["id"]

    # Only an admin can approve this library for public discovery.
    db = SessionLocal()
    db.add(User(email="review_admin@pustak.local", hashed_password=get_password_hash("AdminPassword123!"),
                full_name="Review Admin", role=UserRole.ADMIN, is_active=True))
    db.commit(); db.close()
    admin_token = client.post("/api/v1/auth/login", json={"email": "review_admin@pustak.local", "password": "AdminPassword123!"}).json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    assert client.get("/api/v1/libraries/admin/all", headers=reader_headers).status_code == 403
    review = client.put(f"/api/v1/libraries/admin/{library_id}/status", json={"status": "approved", "review_version": lib_data["review_version"]}, headers=admin_headers)
    assert review.status_code == 200 and review.json()["status"] == "approved"

    # 5. Fetch my library profile
    me_resp = client.get("/api/v1/libraries/me", headers=owner_headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["id"] == library_id

    # 6. Update my library profile
    update_resp = client.put("/api/v1/libraries/me", json={
        "phone": "+911199999999"
    }, headers=owner_headers)
    assert update_resp.status_code == 200
    assert update_resp.json()["phone"] == "+911199999999"

    # 7. Nearby Search Test (From India Gate: 28.6129, 77.2295)
    # Distance between CP and India Gate is roughly 2.4 km
    nearby_resp = client.get("/api/v1/libraries/nearby", params={
        "latitude": 28.6129,
        "longitude": 77.2295,
        "radius_km": 5.0
    })
    assert nearby_resp.status_code == 200
    nearby_list = nearby_resp.json()
    assert len(nearby_list) >= 1
    
    # Verify distance calculation
    found = next((item for item in nearby_list if item["id"] == library_id), None)
    assert found is not None
    assert 2.0 <= found["distance_km"] <= 3.0  # Approx 2.4 km!

    # 8. Nearby Search with very small radius (0.5 km) -> should exclude this library
    far_resp = client.get("/api/v1/libraries/nearby", params={
        "latitude": 28.6129,
        "longitude": 77.2295,
        "radius_km": 0.5
    })
    assert far_resp.status_code == 200
    far_list = far_resp.json()
    assert not any(item["id"] == library_id for item in far_list)

    assert client.put("/api/v1/libraries/me", json={"latitude": 10}, headers=owner_headers).status_code == 422
    assert client.put("/api/v1/libraries/me", json={"status": "approved"}, headers=owner_headers).status_code == 422
    changed = client.put("/api/v1/libraries/me", json={"name": "Central Reading Library"}, headers=owner_headers)
    assert changed.status_code == 200 and changed.json()["status"] == "pending"
    assert client.get(f"/api/v1/libraries/{library_id}").status_code == 404
    stale = client.put(f"/api/v1/libraries/admin/{library_id}/status", json={
        "status": "approved", "review_version": review.json()["review_version"]}, headers=admin_headers)
    assert stale.status_code == 409
    approved = client.put(f"/api/v1/libraries/admin/{library_id}/status", json={
        "status": "approved", "review_version": changed.json()["review_version"]}, headers=admin_headers)
    assert approved.status_code == 200
    suspended = client.put(f"/api/v1/libraries/admin/{library_id}/status", json={
        "status": "suspended", "review_version": approved.json()["review_version"]}, headers=admin_headers)
    assert suspended.status_code == 200
    edited = client.put("/api/v1/libraries/me", json={"name": "Another Library Name"}, headers=owner_headers)
    assert edited.status_code == 200 and edited.json()["status"] == "suspended"
