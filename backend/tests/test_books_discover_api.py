import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import SessionLocal, Base, engine
from app.models.user import User
from app.models.library import Library, LibraryStatus
from app.models.book import Book
from app.models.inventory import LibraryInventory

client = TestClient(app)


def cleanup():
    db = SessionLocal()
    try:
        db.query(LibraryInventory).delete()
        db.query(Book).filter(Book.isbn.in_(["9780062316097", "9781455586691"])).delete()
        db.query(Library).filter(Library.name.in_([
            "CP Neighborhood Library",
            "Gurgaon Cyber Hub Library"
        ])).delete()
        db.query(User).filter(User.email.in_([
            "owner_cp@pustak.local",
            "owner_ggn@pustak.local"
        ])).delete()
        db.commit()
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    cleanup()
    yield
    cleanup()


def test_discover_nearby_books():
    """
    Test that the /books/discover endpoint accurately calculates nearby library distances
    and filters books by proximity to the reader.
    """
    # 1. Register Owner 1 (CP - Central Delhi)
    client.post("/api/v1/auth/register", json={
        "email": "owner_cp@pustak.local",
        "password": "Password123!",
        "full_name": "CP Owner",
        "role": "library_owner"
    })
    token_cp = client.post("/api/v1/auth/login", json={
        "email": "owner_cp@pustak.local",
        "password": "Password123!"
    }).json()["access_token"]
    headers_cp = {"Authorization": f"Bearer {token_cp}"}

    lib_cp_resp = client.post("/api/v1/libraries/", json={
        "name": "CP Neighborhood Library",
        "address": "Inner Circle, CP, New Delhi",
        "latitude": 28.6315,
        "longitude": 77.2167
    }, headers=headers_cp)
    assert lib_cp_resp.status_code == 201
    db = SessionLocal(); db.query(Library).filter(Library.id == lib_cp_resp.json()["id"]).update({"status": LibraryStatus.APPROVED}); db.commit(); db.close()

    # 2. Register Owner 2 (Gurgaon - Far away ~21 km)
    client.post("/api/v1/auth/register", json={
        "email": "owner_ggn@pustak.local",
        "password": "Password123!",
        "full_name": "GGN Owner",
        "role": "library_owner"
    })
    token_ggn = client.post("/api/v1/auth/login", json={
        "email": "owner_ggn@pustak.local",
        "password": "Password123!"
    }).json()["access_token"]
    headers_ggn = {"Authorization": f"Bearer {token_ggn}"}

    lib_ggn_resp = client.post("/api/v1/libraries/", json={
        "name": "Gurgaon Cyber Hub Library",
        "address": "DLF Cyber City, Gurgaon",
        "latitude": 28.4950,
        "longitude": 77.0895
    }, headers=headers_ggn)
    assert lib_ggn_resp.status_code == 201
    db = SessionLocal(); db.query(Library).filter(Library.id == lib_ggn_resp.json()["id"]).update({"status": LibraryStatus.APPROVED}); db.commit(); db.close()

    # 3. Add Book 1: Sapiens (Stocked in CP Library)
    b1_resp = client.post("/api/v1/books/", json={
        "title": "Sapiens",
        "author": "Yuval Noah Harari",
        "isbn": "9780062316097",
        "genre": "History"
    }, headers=headers_cp)
    b1_id = b1_resp.json()["id"]

    client.post("/api/v1/inventory/", json={
        "book_id": b1_id,
        "total_copies": 2,
        "rental_price_per_day": 2.5,
        "security_deposit": 20.0,
        "condition": "good"
    }, headers=headers_cp)

    # 4. Add Book 2: Deep Work (Stocked in Gurgaon Library)
    b2_resp = client.post("/api/v1/books/", json={
        "title": "Deep Work",
        "author": "Cal Newport",
        "isbn": "9781455586691",
        "genre": "Productivity"
    }, headers=headers_ggn)
    b2_id = b2_resp.json()["id"]

    client.post("/api/v1/inventory/", json={
        "book_id": b2_id,
        "total_copies": 3,
        "rental_price_per_day": 3.0,
        "security_deposit": 25.0,
        "condition": "new"
    }, headers=headers_ggn)

    # 5. Reader at India Gate (28.6129, 77.2295) searches within 5 km
    # CP is ~2.4 km away (within 5 km), Gurgaon is ~21 km away (outside 5 km)
    resp_5km = client.get("/api/v1/books/discover", params={
        "latitude": 28.6129,
        "longitude": 77.2295,
        "radius_km": 5.0
    })
    assert resp_5km.status_code == 200
    results_5km = resp_5km.json()
    assert len(results_5km) == 1
    assert results_5km[0]["book"]["title"] == "Sapiens"
    assert 2.0 <= results_5km[0]["closest_distance_km"] <= 3.0
    assert results_5km[0]["min_rental_price_per_day"] == 2.5

    # 6. Reader expands search radius to 30 km -> both books should appear
    resp_30km = client.get("/api/v1/books/discover", params={
        "latitude": 28.6129,
        "longitude": 77.2295,
        "radius_km": 30.0
    })
    assert resp_30km.status_code == 200
    results_30km = resp_30km.json()
    assert len(results_30km) == 2
    # Sapiens is closer (~2.4 km) than Deep Work (~21 km), so Sapiens must be first
    assert results_30km[0]["book"]["title"] == "Sapiens"
    assert results_30km[1]["book"]["title"] == "Deep Work"

    for sort, expected in [("title", ["Deep Work", "Sapiens"]), ("price", ["Sapiens", "Deep Work"])]:
        response = client.get("/api/v1/books/discover", params={
            "latitude": 28.6129, "longitude": 77.2295, "radius_km": 30, "sort": sort,
        })
        assert response.status_code == 200
        assert [item["book"]["title"] for item in response.json()] == expected
    assert client.get("/api/v1/books/discover", params={
        "latitude": 28.6129, "longitude": 77.2295, "sort": "invalid",
    }).status_code == 422
