import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
import enum
from app.db.session import Base


class LibraryStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    SUSPENDED = "suspended"


class Library(Base):
    """
    Represents a physical neighborhood library owned by a library_owner.
    """
    __tablename__ = "libraries"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    owner_id = Column(String(36), ForeignKey("users.id"), unique=True, nullable=False)
    name = Column(String(150), nullable=False)
    address = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    
    # Geolocation coordinates for nearby distance calculations
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    
    status = Column(Enum(LibraryStatus), default=LibraryStatus.PENDING, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    owner = relationship("User", backref="library")
    inventory = relationship("LibraryInventory", back_populates="library", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Library(id={self.id}, name='{self.name}', status={self.status})>"
