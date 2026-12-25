import enum
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Float, Enum
from app.db.session import Base


class UserRole(str, enum.Enum):
    """The four user roles supported on the PUSTAK platform."""
    READER = "reader"
    LIBRARY_OWNER = "library_owner"
    DELIVERY_PARTNER = "delivery_partner"
    ADMIN = "admin"


class User(Base):
    """
    User model representing Readers, Library Owners, Delivery Partners, and Admins.
    """
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=True)
    role = Column(Enum(UserRole), default=UserRole.READER, nullable=False)
    
    # Geolocation coordinates (used for distance calculation to nearby libraries)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    address = Column(String(255), nullable=True)
    
    is_active = Column(Boolean, default=True, nullable=False)
    email_verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"
