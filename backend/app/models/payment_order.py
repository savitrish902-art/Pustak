import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from app.db.session import Base


class PaymentOrder(Base):
    __tablename__ = "payment_orders"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    inventory_id = Column(String(36), ForeignKey("library_inventory.id"), nullable=False)
    rental_days = Column(Integer, nullable=False)
    delivery_address = Column(String(255), nullable=False)
    amount_paise = Column(Integer, nullable=False)
    provider_order_id = Column(String(100), unique=True, nullable=False, index=True)
    provider_payment_id = Column(String(100), unique=True, nullable=True)
    rental_id = Column(String(36), ForeignKey("rentals.id"), nullable=True)
    status = Column(String(30), nullable=False, default="created")
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
