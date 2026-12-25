import hashlib
import hmac
import json

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.core.security import get_password_hash
from app.db.session import Base, SessionLocal, engine
from app.models.book import Book
from app.models.inventory import LibraryInventory
from app.models.library import Library, LibraryStatus
from app.models.payment import Transaction, TransactionStatus, TransactionType
from app.models.payment_order import PaymentOrder
from app.models.rental import Rental
from app.models.user import User, UserRole
from app.api.v1.endpoints import payments


def test_sandbox_checkout_and_webhook(monkeypatch):
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(settings, "PAYMENT_MODE", "razorpay_test")
    monkeypatch.setattr(settings, "RAZORPAY_TEST_KEY_ID", "rzp_test_example")
    monkeypatch.setattr(settings, "RAZORPAY_TEST_KEY_SECRET", "test-key-secret")
    monkeypatch.setattr(settings, "RAZORPAY_TEST_WEBHOOK_SECRET", "webhook-test-secret")
    orders = {}
    def create_order(amount, receipt):
        order_id = f"order_{len(orders) + 1}"
        orders[order_id] = {"id": order_id, "amount": amount, "currency": "INR"}
        return orders[order_id]
    def fetch_payment(payment_id):
        order_id = "order_" + payment_id.split("_")[1]
        return {"id": payment_id, "order_id": order_id, "amount": orders[order_id]["amount"],
                "currency": "INR", "status": "captured"}
    monkeypatch.setattr(payments.gateway, "create_order", create_order)
    monkeypatch.setattr(payments.gateway, "fetch_payment", fetch_payment)
    db = SessionLocal()
    try:
        owner = User(email="sandbox-owner@pustak.local", full_name="Owner", role=UserRole.LIBRARY_OWNER,
                     hashed_password=get_password_hash("Password123!"))
        reader = User(email="sandbox-reader@pustak.local", full_name="Reader", role=UserRole.READER,
                      hashed_password=get_password_hash("Password123!"))
        db.add_all([owner, reader]); db.flush()
        library = Library(owner_id=owner.id, name="Sandbox Library", address="Test Street 123",
                          latitude=28.6, longitude=77.2, status=LibraryStatus.APPROVED)
        book = Book(title="Sandbox Book", author="Test Author", isbn="9780000000042")
        db.add_all([library, book]); db.flush()
        stock = LibraryInventory(library_id=library.id, book_id=book.id, total_copies=2, available_copies=2,
                                 rental_price_per_day=2, security_deposit=20)
        db.add(stock); db.commit()
        inventory_id = stock.id
    finally:
        db.close()
    client = TestClient(app)
    token = client.post("/api/v1/auth/login", json={"email": "sandbox-reader@pustak.local", "password": "Password123!"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"inventory_id": inventory_id, "rental_days": 7, "delivery_address": "Test Address 123"}
    assert client.post("/api/v1/rentals/", json=payload, headers=headers).status_code == 409
    assert client.get("/api/v1/payments/test-review", headers=headers).status_code == 403
    first = client.post("/api/v1/payments/orders", json=payload, headers=headers).json()
    assert first["amount"] == 6400
    confirmation = {"order_id": first["order_id"], "payment_id": "pay_1", "signature": "0" * 64}
    assert client.post("/api/v1/payments/confirm", json=confirmation, headers=headers).status_code == 400
    confirmation["signature"] = hmac.new(b"test-key-secret", b"order_1|pay_1", hashlib.sha256).hexdigest()
    result = client.post("/api/v1/payments/confirm", json=confirmation, headers=headers)
    assert result.status_code == 200
    rental_id = result.json()["id"]
    assert client.post("/api/v1/payments/confirm", json=confirmation, headers=headers).json()["id"] == rental_id
    event = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_1", "order_id": "order_1"}}}}).encode()
    assert client.post("/api/v1/payments/razorpay-test-webhook", content=event).status_code == 400
    signature = hmac.new(b"webhook-test-secret", event, hashlib.sha256).hexdigest()
    assert client.post("/api/v1/payments/razorpay-test-webhook", content=event,
                       headers={"X-Razorpay-Signature": signature}).status_code == 200
    assert client.post(f"/api/v1/rentals/{rental_id}/cancel", headers=headers).status_code == 200
    db = SessionLocal()
    try:
        refund = db.query(Transaction).filter(Transaction.rental_id == rental_id, Transaction.type == TransactionType.DEPOSIT_REFUND).one()
        assert refund.status == TransactionStatus.PENDING and refund.payment_method == "razorpay_test"
    finally:
        db.close()
    second = client.post("/api/v1/payments/orders", json=payload, headers=headers).json()
    db = SessionLocal()
    try:
        db.query(LibraryInventory).filter(LibraryInventory.id == inventory_id).update({"rental_price_per_day": 3})
        db.commit()
    finally:
        db.close()
    event = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_2", "order_id": second["order_id"]}}}}).encode()
    signature = hmac.new(b"webhook-test-secret", event, hashlib.sha256).hexdigest()
    assert client.post("/api/v1/payments/razorpay-test-webhook", content=event,
                       headers={"X-Razorpay-Signature": signature}).json()["status"] == "needs_refund"
    db = SessionLocal()
    try:
        assert db.query(PaymentOrder).filter_by(provider_order_id=second["order_id"]).one().rental_id is None
    finally:
        db.close()
