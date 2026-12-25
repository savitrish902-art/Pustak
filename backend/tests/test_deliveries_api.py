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
        db.query(Book).filter(Book.isbn == "9780307474278").delete()
        db.query(Library).filter(Library.name == "Delivery Test Library").delete()
        db.query(User).filter(User.email.in_([
            "deliv_owner@pustak.local",
            "deliv_reader@pustak.local",
            "deliv_driver@pustak.local",
            "deliv_driver2@pustak.local"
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


def test_delivery_partner_workflow_and_otp():
    # 1. Register Owner, Library, and Stock a book
    client.post("/api/v1/auth/register", json={
        "email": "deliv_owner@pustak.local",
        "password": "Password123!",
        "full_name": "Library Owner",
        "role": "library_owner"
    })
    token_owner = client.post("/api/v1/auth/login", json={
        "email": "deliv_owner@pustak.local",
        "password": "Password123!"
    }).json()["access_token"]
    headers_owner = {"Authorization": f"Bearer {token_owner}"}

    lib_resp = client.post("/api/v1/libraries/", json={
        "name": "Delivery Test Library",
        "address": "Connaught Place, New Delhi",
        "latitude": 28.6315,
        "longitude": 77.2167
    }, headers=headers_owner)
    db = SessionLocal(); db.query(Library).filter(Library.id == lib_resp.json()["id"]).update({"status": LibraryStatus.APPROVED}); db.commit(); db.close()

    book_resp = client.post("/api/v1/books/", json={
        "title": "One Hundred Years of Solitude",
        "author": "Gabriel Garcia Marquez",
        "isbn": "9780307474278",
        "genre": "Fiction"
    }, headers=headers_owner)
    book_id = book_resp.json()["id"]

    inv_resp = client.post("/api/v1/inventory/", json={
        "book_id": book_id,
        "total_copies": 2,
        "rental_price_per_day": 3.0,
        "security_deposit": 30.0,
        "condition": "new"
    }, headers=headers_owner)
    inventory_id = inv_resp.json()["id"]

    # 2. Register Reader and place order
    client.post("/api/v1/auth/register", json={
        "email": "deliv_reader@pustak.local",
        "password": "Password123!",
        "full_name": "Test Reader",
        "role": "reader"
    })
    token_reader = client.post("/api/v1/auth/login", json={
        "email": "deliv_reader@pustak.local",
        "password": "Password123!"
    }).json()["access_token"]
    headers_reader = {"Authorization": f"Bearer {token_reader}"}

    rent_resp = client.post("/api/v1/rentals/", json={
        "inventory_id": inventory_id,
        "rental_days": 7,
        "delivery_address": "House 12, Lajpat Nagar, New Delhi"
    }, headers=headers_reader)
    rental_id = rent_resp.json()["id"]
    reader_delivery_otp = rent_resp.json()["delivery_otp"]
    db = SessionLocal()
    stored_rental = db.query(Rental).filter(Rental.id == rental_id).first()
    assert stored_rental.delivery_otp == "v1" and stored_rental.return_otp == "v1"
    assert reader_delivery_otp.isascii() and reader_delivery_otp.isdigit()
    db.close()

    # 3. Library Owner confirms & packs the book
    client.put(f"/api/v1/rentals/{rental_id}/confirm", headers=headers_owner)

    # 4. Register Delivery Partner
    client.post("/api/v1/auth/register", json={
        "email": "deliv_driver@pustak.local",
        "password": "Password123!",
        "full_name": "Ramesh Kumar (Rider)",
        "role": "delivery_partner"
    })
    token_driver = client.post("/api/v1/auth/login", json={
        "email": "deliv_driver@pustak.local",
        "password": "Password123!"
    }).json()["access_token"]
    headers_driver = {"Authorization": f"Bearer {token_driver}"}

    # 5. Delivery Partner checks available delivery tasks
    available_resp = client.get("/api/v1/deliveries/available", headers=headers_driver)
    assert available_resp.status_code == 200
    tasks = available_resp.json()
    assert len(tasks) == 1
    assert tasks[0]["rental_id"] == rental_id
    assert tasks[0]["payout_amount"] == 30.0

    # 6. Delivery Partner accepts pickup from library
    accept_resp = client.post(f"/api/v1/deliveries/{rental_id}/accept", headers=headers_driver)
    assert accept_resp.status_code == 200
    assert accept_resp.json()["status"] == "out_for_delivery"
    assert accept_resp.json()["delivery_partner_id"] is not None
    # OTPs must NEVER be exposed to delivery partners
    assert accept_resp.json()["delivery_otp"] is None
    assert accept_resp.json()["return_otp"] is None

    # 6b. Second Delivery Partner must NOT see or verify Driver 1's active delivery
    client.post("/api/v1/auth/register", json={
        "email": "deliv_driver2@pustak.local",
        "password": "Password123!",
        "full_name": "Second Rider",
        "role": "delivery_partner"
    })
    token_driver2 = client.post("/api/v1/auth/login", json={
        "email": "deliv_driver2@pustak.local",
        "password": "Password123!"
    }).json()["access_token"]
    headers_driver2 = {"Authorization": f"Bearer {token_driver2}"}

    driver1_runs = client.get("/api/v1/deliveries/active-run", headers=headers_driver).json()
    driver2_runs = client.get("/api/v1/deliveries/active-run", headers=headers_driver2).json()
    assert len(driver1_runs) == 1
    assert driver1_runs[0]["delivery_otp"] is None
    assert driver1_runs[0]["return_otp"] is None
    assert len(driver2_runs) == 0

    # Reader still sees their own Delivery OTP
    reader_rentals = client.get("/api/v1/rentals/my-rentals", headers=headers_reader).json()
    assert reader_rentals[0]["delivery_otp"] == reader_delivery_otp

    other_driver_otp = client.post(f"/api/v1/deliveries/{rental_id}/verify-otp", json={
        "otp_code": reader_delivery_otp
    }, headers=headers_driver2)
    assert other_driver_otp.status_code == 403
    assert "not assigned" in other_driver_otp.json()["detail"]

    # 7. Submit wrong OTP code -> should fail with 400
    wrong_otp_resp = client.post(f"/api/v1/deliveries/{rental_id}/verify-otp", json={
        "otp_code": "0000"
    }, headers=headers_driver)
    assert wrong_otp_resp.status_code == 400
    assert "Invalid Delivery OTP" in wrong_otp_resp.json()["detail"]

    # Fifth bad code locks verification for ten minutes; successful verification resets it.
    db = SessionLocal()
    db.query(Rental).filter(Rental.id == rental_id).update({"otp_attempts": 4, "otp_locked_until": None})
    db.commit(); db.close()
    fifth_bad = client.post(f"/api/v1/deliveries/{rental_id}/verify-otp", json={"otp_code": "0000"}, headers=headers_driver)
    assert fifth_bad.status_code == 400
    locked_attempt = client.post(f"/api/v1/deliveries/{rental_id}/verify-otp", json={"otp_code": reader_delivery_otp}, headers=headers_driver)
    assert locked_attempt.status_code == 429
    db = SessionLocal()
    db.query(Rental).filter(Rental.id == rental_id).update({"otp_attempts": 0, "otp_locked_until": None})
    db.commit(); db.close()

    # 8. Submit correct OTP code -> should succeed and activate loan!
    correct_otp_resp = client.post(f"/api/v1/deliveries/{rental_id}/verify-otp", json={
        "otp_code": reader_delivery_otp
    }, headers=headers_driver)
    assert correct_otp_resp.status_code == 200
    activated_order = correct_otp_resp.json()
    assert activated_order["status"] == "active"
    assert activated_order["start_date"] is not None
    assert activated_order["due_date"] is not None
    assert activated_order["delivery_otp"] is None
    assert activated_order["return_otp"] is None

    # 9. Reader requests a return and receives a separate return OTP.
    return_request = client.post(f"/api/v1/rentals/{rental_id}/request-return", headers=headers_reader)
    assert return_request.status_code == 200
    return_otp = return_request.json()["return_otp"]
    assert return_otp and return_otp.isdigit() and len(return_otp) == 4

    # 10. Assigned delivery partner collects the book and verifies the code.
    return_tasks = client.get("/api/v1/deliveries/returns/available", headers=headers_driver).json()
    assert any(task["rental_id"] == rental_id for task in return_tasks)
    accept_return = client.post(f"/api/v1/deliveries/{rental_id}/accept-return", headers=headers_driver)
    assert accept_return.status_code == 200
    assert accept_return.json()["return_otp"] is None
    verify_return = client.post(f"/api/v1/deliveries/{rental_id}/verify-return-otp", json={"otp_code": return_otp}, headers=headers_driver)
    assert verify_return.status_code == 200
    assert verify_return.json()["status"] == "returned"

    # 11. Library inspects the book and records the deposit refund.
    complete_return = client.post(f"/api/v1/rentals/{rental_id}/complete-return", json={"damage_fee": 5.0}, headers=headers_owner)
    assert complete_return.status_code == 200
    assert complete_return.json()["status"] == "completed"
    assert complete_return.json()["refund_amount"] == 25.0

    notifications = client.get("/api/v1/notifications/", headers=headers_reader).json()
    assert notifications["unread_count"] == 8
    assert {item["event"] for item in notifications["items"]} == {
        "requested", "confirmed", "out_for_delivery", "active", "return_requested",
        "return_in_transit", "returned", "completed"
    }
    notification_id = notifications["items"][0]["id"]
    assert client.post(f"/api/v1/notifications/{notification_id}/read", headers=headers_driver).status_code == 404
    assert client.post(f"/api/v1/notifications/{notification_id}/read", headers=headers_reader).status_code == 200
    assert client.get("/api/v1/notifications/", headers=headers_reader).json()["unread_count"] == 7
    assert client.post("/api/v1/notifications/read-all", headers=headers_reader).status_code == 200
    assert client.get("/api/v1/notifications/", headers=headers_reader).json()["unread_count"] == 0
    owner_notifications = client.get("/api/v1/notifications/", headers=headers_owner).json()
    assert {item["event"] for item in owner_notifications["items"]} == {"requested", "returned"}
