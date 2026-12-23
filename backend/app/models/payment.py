import uuid
from datetime import datetime, timezone
import enum
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.db.session import Base


class TransactionType(str, enum.Enum):
    INITIAL_PAYMENT = "initial_payment"       # Rental fee + Security Deposit + Delivery Fee
    DEPOSIT_REFUND = "deposit_refund"         # Refund returned to reader
    LATE_FEE_DEDUCTION = "late_fee_deduction" # Overdue penalty
    DAMAGE_DEDUCTION = "damage_deduction"     # Damage fee retained


class TransactionStatus(str, enum.Enum):
    SUCCESS = "success"
    PENDING = "pending"
    FAILED = "failed"


class Transaction(Base):
    """
    Records financial payments, deposits, and refunds (simulated for MVP).
    """
    __tablename__ = "transactions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    rental_id = Column(String(36), ForeignKey("rentals.id"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)

    amount = Column(Float, nullable=False)
    type = Column(Enum(TransactionType), nullable=False)
    status = Column(Enum(TransactionStatus), default=TransactionStatus.SUCCESS, nullable=False)
    
    payment_method = Column(String(50), default="simulated_gateway", nullable=False)
    gateway_reference = Column(String(100), default=lambda: f"SIM_PAY_{uuid.uuid4().hex[:12].upper()}", nullable=False)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    rental = relationship("Rental", back_populates="transactions")
    user = relationship("User")

    def __repr__(self):
        return f"<Transaction(id={self.id}, type={self.type}, amount={self.amount})>"
