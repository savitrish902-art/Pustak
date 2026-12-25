import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import SessionLocal, Base, engine
from app.db.init_db import init_db
from app.models.user import User
from app.models.library import Library, LibraryStatus
from app.models.book import Book
from app.models.inventory import LibraryInventory
from app.models.rental import Rental
from app.models.payment import Transaction

client = TestClient(app)


def cleanup():
    db = SessionLocal()
    try:
        db.query(Transaction).delete()
        db.query(Rental).delete()
        db.query(LibraryInventory).delete()
        db.query(Book).filter(Book.isbn == "9780544003415").delete()
        db.query(Library).filter(Library.name == "Lord of the Rings Library").delete()
        db.query(User).filter(User.email.in_([
            "rental_owner@pustak.local",
            "rental_reader@pustak.local"
        ])).delete()
        db.commit()
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    init_db()
    cleanup()
    yield
    cleanup()


def test_rental_order_lifecycle():
    # 1. Register Library Owner & Library
    client.post("/api/v1/auth/register", json={
        "email": "rental_owner@pustak.local",
        "password": "Password123!",
        "full_name": "Library Owner Bilbo",
        "role": "library_owner"
    })
    token_owner = client.post("/api/v1/auth/login", json={
        "email": "rental_owner@pustak.local",
        "password": "Password123!"
    }).json()["access_token"]
    headers_owner = {"Authorization": f"Bearer {token_owner}"}

    lib_resp = client.post("/api/v1/libraries/", json={
        "name": "Lord of the Rings Library",
        "address": "Shire Street 1, New Delhi",
        "latitude": 28.6139,
        "longitude": 77.2090
    }, headers=headers_owner)
    library_id = lib_resp.json()["id"]
    db = SessionLocal(); db.query(Library).filter(Library.id == library_id).update({"status": LibraryStatus.APPROVED}); db.commit(); db.close()

    # 2. Add Book & Stock 2 copies
    book_resp = client.post("/api/v1/books/", json={
        "title": "The Hobbit",
        "author": "J.R.R. Tolkien",
        "isbn": "9780544003415",
        "genre": "Fantasy"
    }, headers=headers_owner)
    book_id = book_resp.json()["id"]

    inv_resp = client.post("/api/v1/inventory/", json={
        "book_id": book_id,
        "total_copies": 2,
        "rental_price_per_day": 2.0,
        "security_deposit": 20.0,
        "condition": "good"
    }, headers=headers_owner)
    inventory_id = inv_resp.json()["id"]

    # 3. Register Reader
    client.post("/api/v1/auth/register", json={
        "email": "rental_reader@pustak.local",
        "password": "Password123!",
        "full_name": "Frodo Baggins",
        "role": "reader"
    })
    token_reader = client.post("/api/v1/auth/login", json={
        "email": "rental_reader@pustak.local",
        "password": "Password123!"
    }).json()["access_token"]
    headers_reader = {"Authorization": f"Bearer {token_reader}"}

    # 4. Reader places rental order for 14 days
    rental_payload = {
        "inventory_id": inventory_id,
        "rental_days": 14,
        "delivery_address": "Bag End, Door 1, New Delhi"
    }
    assert client.post("/api/v1/rentals/", json=rental_payload, headers=headers_owner).status_code == 403
    rent_resp = client.post("/api/v1/rentals/", json=rental_payload, headers=headers_reader)
    assert rent_resp.status_code == 201
    rental_data = rent_resp.json()
    assert rental_data["status"] == "requested"
    assert rental_data["rental_days"] == 14
    assert rental_data["rental_fee"] == 28.0   # 2.0 * 14
    assert rental_data["security_deposit"] == 20.0
    assert rental_data["delivery_fee"] == 30.0
    assert rental_data["total_paid"] == 78.0   # 28 + 20 + 30
    assert len(rental_data["delivery_otp"]) == 4
    rental_id = rental_data["id"]
    assert client.put("/api/v1/libraries/me", json={"address": "Another Street 123"}, headers=headers_owner).status_code == 409

    # 5. Verify inventory available copies was decremented from 2 to 1
    my_inv = client.get("/api/v1/inventory/my-library", headers=headers_owner).json()
    assert my_inv[0]["available_copies"] == 1

    # 6. Reader views my rentals
    my_rentals = client.get("/api/v1/rentals/my-rentals", headers=headers_reader).json()
    assert len(my_rentals) == 1
    assert my_rentals[0]["id"] == rental_id
    assert my_rentals[0]["book_title"] == "The Hobbit"

    # 7. Library Owner confirms & packs the book
    lib_orders = client.get("/api/v1/rentals/library-orders", headers=headers_owner).json()
    assert len(lib_orders) == 1
    assert lib_orders[0]["status"] == "requested"

    confirm_resp = client.put(f"/api/v1/rentals/{rental_id}/confirm", headers=headers_owner)
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["status"] == "confirmed"

    # 8. Rent the second copy
    second_rent = client.post("/api/v1/rentals/", json=rental_payload, headers=headers_reader)
    second_rental_id = second_rent.json()["id"]

    # 9. Third rental attempt must fail (0 copies left)
    failed_resp = client.post("/api/v1/rentals/", json=rental_payload, headers=headers_reader)
    assert failed_resp.status_code == 400
    assert "currently rented out" in failed_resp.json()["detail"]

    # 10. Reader cancels before courier pickup and stock is restored.
    cancel_resp = client.post(f"/api/v1/rentals/{second_rental_id}/cancel", headers=headers_reader)
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"
    my_inv = client.get("/api/v1/inventory/my-library", headers=headers_owner).json()
    assert my_inv[0]["available_copies"] == 1
    updated = client.put(f"/api/v1/inventory/{inventory_id}", json={"total_copies": 3}, headers=headers_owner)
    assert updated.status_code == 200
    assert updated.json()["available_copies"] == 2
    assert client.put(f"/api/v1/inventory/{inventory_id}", json={"available_copies": 3}, headers=headers_owner).status_code == 400
    assert client.put(f"/api/v1/inventory/{inventory_id}", json={"total_copies": None}, headers=headers_owner).status_code == 422
    assert client.delete(f"/api/v1/inventory/{inventory_id}", headers=headers_owner).status_code == 409
