import uuid
from datetime import datetime, timezone, timedelta
import enum
import secrets
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.db.session import Base


class RentalStatus(str, enum.Enum):
    REQUESTED = "requested"                   # Reader paid demo fee; awaiting library packing
    CONFIRMED = "confirmed"                   # Library packed book; waiting for delivery partner
    OUT_FOR_DELIVERY = "out_for_delivery"     # Delivery partner picked up package from library
    ACTIVE = "active"                         # Delivered to reader with OTP; reading period running
    RETURN_REQUESTED = "return_requested"     # Reader clicked request return
    RETURN_IN_TRANSIT = "return_in_transit"   # Driver picked up book from reader
    RETURNED = "returned"                     # Returned to library; under condition inspection
    COMPLETED = "completed"                   # Inspection passed; deposit refunded
    CANCELLED = "cancelled"                   # Order cancelled


def generate_otp() -> str:
    """Generate a cryptographically secure 4-digit numeric OTP string."""
    return f"{secrets.randbelow(9000) + 1000}"


class Rental(Base):
    """
    Represents a book rental order placed by a Reader from a Library.
    """
    __tablename__ = "rentals"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    reader_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    library_id = Column(String(36), ForeignKey("libraries.id"), nullable=False, index=True)
    inventory_id = Column(String(36), ForeignKey("library_inventory.id"), nullable=False, index=True)
    delivery_partner_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)

    # Duration & Financials
    rental_days = Column(Integer, nullable=False, default=14)
    daily_rate = Column(Float, nullable=False)
    security_deposit = Column(Float, nullable=False)
    rental_fee = Column(Float, nullable=False)
    delivery_fee = Column(Float, nullable=False, default=30.0)
    total_paid = Column(Float, nullable=False)

    # Post-Rental Adjustments
    late_fee = Column(Float, default=0.0, nullable=False)
    damage_fee = Column(Float, default=0.0, nullable=False)
    refund_amount = Column(Float, default=0.0, nullable=False)

    status = Column(Enum(RentalStatus), default=RentalStatus.REQUESTED, nullable=False)
    delivery_address = Column(String(255), nullable=False)

    # Secure OTPs for verification
    delivery_otp = Column(String(6), default=generate_otp, nullable=False)
    return_otp = Column(String(6), default=generate_otp, nullable=False)
    otp_attempts = Column(Integer, default=0, nullable=False)
    otp_locked_until = Column(DateTime, nullable=True)

    # Timestamps
    start_date = Column(DateTime, nullable=True)
    due_date = Column(DateTime, nullable=True)
    returned_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    reader = relationship("User", foreign_keys=[reader_id])
    library = relationship("Library", foreign_keys=[library_id])
    inventory = relationship("LibraryInventory", foreign_keys=[inventory_id])
    delivery_partner = relationship("User", foreign_keys=[delivery_partner_id])
    transactions = relationship("Transaction", back_populates="rental", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Rental(id={self.id}, reader_id={self.reader_id}, status={self.status})>"
