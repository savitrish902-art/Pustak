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
    """Clean up test books, inventory, and users."""
    db = SessionLocal()
    try:
        db.query(LibraryInventory).delete()
        db.query(Book).filter(Book.isbn == "9780143127741").delete()
        db.query(Library).filter(Library.name == "Delhi South Public Library").delete()
        db.query(User).filter(User.email.in_([
            "inv_owner_test@pustak.local",
            "inv_reader_test@pustak.local"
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


def test_books_and_inventory_api():
    # 1. Register a Library Owner and their library
    client.post("/api/v1/auth/register", json={
        "email": "inv_owner_test@pustak.local",
        "password": "Password123!",
        "full_name": "Meera Joshi",
        "role": "library_owner"
    })
    owner_token = client.post("/api/v1/auth/login", json={
        "email": "inv_owner_test@pustak.local",
        "password": "Password123!"
    }).json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # Register library
    lib_resp = client.post("/api/v1/libraries/", json={
        "name": "Delhi South Public Library",
        "address": "Hauz Khas, New Delhi",
        "phone": "+911126543210",
        "latitude": 28.5494,
        "longitude": 77.2001
    }, headers=owner_headers)
    assert lib_resp.status_code == 201
    library_id = lib_resp.json()["id"]
    db = SessionLocal(); db.query(Library).filter(Library.id == library_id).update({"status": LibraryStatus.APPROVED}); db.commit(); db.close()

    # 2. Add a Book to the Master Catalog
    book_payload = {
        "title": "Atomic Habits",
        "author": "James Clear",
        "isbn": "9780143127741",
        "genre": "Self-Help",
        "description": "An easy & proven way to build good habits & break bad ones.",
        "publisher": "Avery",
        "publication_year": 2018
    }
    book_resp = client.post("/api/v1/books/", json=book_payload, headers=owner_headers)
    assert book_resp.status_code == 201
    book_data = book_resp.json()
    assert book_data["title"] == "Atomic Habits"
    book_id = book_data["id"]

    # 3. Search books
    search_resp = client.get("/api/v1/books/", params={"query": "Atomic"})
    assert search_resp.status_code == 200
    assert len(search_resp.json()) >= 1
    assert search_resp.json()[0]["author"] == "James Clear"

    # 4. Stock 5 copies of this book in Delhi South Public Library
    inv_payload = {
        "book_id": book_id,
        "total_copies": 5,
        "rental_price_per_day": 2.0,
        "security_deposit": 25.0,
        "condition": "new",
        "baseline_photo_url": "https://example.com/habits.jpg"
    }
    inv_resp = client.post("/api/v1/inventory/", json=inv_payload, headers=owner_headers)
    assert inv_resp.status_code == 201
    inv_data = inv_resp.json()
    assert inv_data["total_copies"] == 5
    assert inv_data["available_copies"] == 5
    assert inv_data["rental_price_per_day"] == 2.0
    inventory_id = inv_data["id"]

    # 5. Fetch my library inventory
    my_inv_resp = client.get("/api/v1/inventory/my-library", headers=owner_headers)
    assert my_inv_resp.status_code == 200
    assert len(my_inv_resp.json()) == 1
    assert my_inv_resp.json()[0]["book"]["title"] == "Atomic Habits"

    # 6. Update inventory (e.g. adjust rental price to $1.75/day)
    update_resp = client.put(f"/api/v1/inventory/{inventory_id}", json={
        "rental_price_per_day": 1.75
    }, headers=owner_headers)
    assert update_resp.status_code == 200
    assert update_resp.json()["rental_price_per_day"] == 1.75

    # 7. Public view of library inventory
    pub_inv_resp = client.get(f"/api/v1/inventory/library/{library_id}")
    assert pub_inv_resp.status_code == 200
    assert len(pub_inv_resp.json()) == 1
