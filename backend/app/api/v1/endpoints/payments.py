import json
import re
import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import update
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.api.v1.endpoints.rentals import build_rental, format_rental_response
from app.core.config import settings
from app.core.dependencies import require_role
from app.db.session import get_db
from app.models.inventory import LibraryInventory
from app.models.library import LibraryStatus
from app.models.payment_order import PaymentOrder
from app.models.payment import Transaction, TransactionStatus, TransactionType
from app.models.rental import Rental
from app.models.user import User, UserRole
from app.schemas.rental import RentalCreate
from app.services import razorpay_test as gateway

router = APIRouter(prefix="/payments", tags=["Payments"])


class PaymentConfirmation(BaseModel):
    order_id: str = Field(min_length=5, max_length=100, pattern=r"^order_[A-Za-z0-9]+$")
    payment_id: str = Field(min_length=5, max_length=100, pattern=r"^pay_[A-Za-z0-9]+$")
    signature: str = Field(min_length=64, max_length=64, pattern=r"^[a-f0-9]+$")


@router.get("/mode")
def payment_mode():
    return {"mode": settings.PAYMENT_MODE}


@router.get("/test-review")
def test_payment_review(user: User = Depends(require_role([UserRole.ADMIN])), db: Session = Depends(get_db)):
    if settings.PAYMENT_MODE != "razorpay_test":
        return []
    pending_refunds = db.query(Transaction.rental_id).filter(
        Transaction.type == TransactionType.DEPOSIT_REFUND, Transaction.status == TransactionStatus.PENDING)
    orders = db.query(PaymentOrder).filter((PaymentOrder.status == "needs_refund") |
        PaymentOrder.rental_id.in_(pending_refunds)).order_by(PaymentOrder.created_at.desc()).limit(100).all()
    results = []
    for order in orders:
        refund = db.query(Transaction).filter(Transaction.rental_id == order.rental_id,
            Transaction.type == TransactionType.DEPOSIT_REFUND, Transaction.status == TransactionStatus.PENDING).first() if order.rental_id else None
        results.append({"order_id": order.provider_order_id, "payment_id": order.provider_payment_id,
            "rental_id": order.rental_id, "status": "refund_pending" if refund else order.status,
            "refund_paise": round(refund.amount * 100) if refund else order.amount_paise})
    return results


@router.post("/orders")
def create_payment_order(data: RentalCreate, user: User = Depends(require_role([UserRole.READER])),
                         db: Session = Depends(get_db)):
    gateway.require_test_mode()
    inventory = db.query(LibraryInventory).filter(LibraryInventory.id == data.inventory_id).first()
    if not inventory or inventory.available_copies < 1 or inventory.library.status != LibraryStatus.APPROVED:
        raise HTTPException(status_code=409, detail="This book is unavailable.")
    total = round(round(inventory.rental_price_per_day * data.rental_days, 2) +
                  round(inventory.security_deposit, 2) + 30.0, 2)
    paise = round(total * 100)
    provider = gateway.create_order(paise, uuid.uuid4().hex)
    order_id = provider.get("id", "")
    if not re.fullmatch(r"order_[A-Za-z0-9]+", order_id) or provider.get("amount") != paise or provider.get("currency") != "INR":
        raise HTTPException(status_code=502, detail="Unexpected payment order response.")
    order = PaymentOrder(user_id=user.id, inventory_id=data.inventory_id, rental_days=data.rental_days,
        delivery_address=data.delivery_address, amount_paise=paise, provider_order_id=order_id)
    db.add(order)
    db.commit()
    return {"order_id": order_id, "amount": paise, "currency": "INR", "key_id": settings.RAZORPAY_TEST_KEY_ID}


def finalize_payment(db: Session, order: PaymentOrder, payment_id: str) -> Rental | None:
    if order.status == "fulfilled":
        if order.provider_payment_id != payment_id:
            raise HTTPException(status_code=409, detail="Payment does not match this order.")
        return db.get(Rental, order.rental_id)
    if order.status == "needs_refund":
        return None
    payment = gateway.fetch_payment(payment_id)
    if (payment.get("id") != payment_id or payment.get("order_id") != order.provider_order_id or
        payment.get("amount") != order.amount_paise or payment.get("currency") != "INR" or
        payment.get("status") != "captured"):
        raise HTTPException(status_code=409, detail="Payment has not been captured for this order.")
    claimed = db.execute(update(PaymentOrder).where(PaymentOrder.id == order.id, PaymentOrder.status == "created")
                         .values(status="processing", provider_payment_id=payment_id)
                         .execution_options(synchronize_session=False))
    if claimed.rowcount != 1:
        db.rollback()
        db.refresh(order)
        if order.status == "fulfilled" and order.provider_payment_id == payment_id:
            return db.get(Rental, order.rental_id)
        if order.status == "needs_refund":
            return None
        raise HTTPException(status_code=409, detail="Payment is being processed. Try again.")
    # A savepoint preserves the captured-payment record if stock or pricing changed.
    try:
        with db.begin_nested():
            user = db.query(User).filter(User.id == order.user_id, User.is_active.is_(True)).first()
            if not user:
                raise HTTPException(status_code=409, detail="Account is unavailable.")
            rental = build_rental(db, user, RentalCreate(inventory_id=order.inventory_id,
                rental_days=order.rental_days, delivery_address=order.delivery_address),
                payment_id=payment_id, expected_paise=order.amount_paise)
            db.flush()
    except HTTPException:
        order.status = "needs_refund"
        db.commit()
        return None
    order.status = "fulfilled"
    order.rental_id = rental.id
    db.commit()
    db.refresh(rental)
    return rental


@router.post("/confirm")
def confirm_payment(data: PaymentConfirmation, user: User = Depends(require_role([UserRole.READER])),
                    db: Session = Depends(get_db)):
    gateway.require_test_mode()
    order = db.query(PaymentOrder).filter(PaymentOrder.provider_order_id == data.order_id,
                                         PaymentOrder.user_id == user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Payment order not found.")
    message = f"{order.provider_order_id}|{data.payment_id}".encode()
    if not gateway.valid_signature(message, data.signature, settings.RAZORPAY_TEST_KEY_SECRET):
        raise HTTPException(status_code=400, detail="Invalid payment signature.")
    rental = finalize_payment(db, order, data.payment_id)
    if not rental:
        raise HTTPException(status_code=409, detail="Test payment requires a refund. Contact the administrator.")
    return format_rental_response(rental)


@router.post("/razorpay-test-webhook")
async def razorpay_test_webhook(request: Request, x_razorpay_signature: str = Header(default=""),
                                db: Session = Depends(get_db)):
    gateway.require_test_mode()
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > 256_000:
            raise HTTPException(status_code=413, detail="Webhook payload is too large.")
        chunks.extend(chunk)
    body = bytes(chunks)
    if not gateway.valid_signature(body, x_razorpay_signature, settings.RAZORPAY_TEST_WEBHOOK_SECRET):
        raise HTTPException(status_code=400, detail="Invalid webhook signature.")
    return await run_in_threadpool(process_webhook, body, db)


def process_webhook(body: bytes, db: Session):
    try:
        event = json.loads(body)
        if event.get("event") != "payment.captured":
            return {"status": "ignored"}
        payment = event["payload"]["payment"]["entity"]
        order_id, payment_id = payment["order_id"], payment["id"]
        if not isinstance(order_id, str) or not re.fullmatch(r"order_[A-Za-z0-9]+", order_id) or len(order_id) > 100 or not isinstance(payment_id, str):
            raise ValueError("Invalid payment identifiers")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(status_code=400, detail="Invalid webhook payload.")
    order = db.query(PaymentOrder).filter(PaymentOrder.provider_order_id == order_id).first()
    if not order:
        return {"status": "ignored"}
    finalize_payment(db, order, payment_id)
    return {"status": order.status}
