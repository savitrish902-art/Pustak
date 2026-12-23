import uuid
from datetime import datetime, timezone
import enum
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.db.session import Base


class BookCondition(str, enum.Enum):
    NEW = "new"
    GOOD = "good"
    FAIR = "fair"


class LibraryInventory(Base):
    """
    Represents physical book copies stocked in a specific library.
    """
    __tablename__ = "library_inventory"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    library_id = Column(String(36), ForeignKey("libraries.id"), nullable=False, index=True)
    book_id = Column(String(36), ForeignKey("books.id"), nullable=False, index=True)
    
    total_copies = Column(Integer, default=1, nullable=False)
    available_copies = Column(Integer, default=1, nullable=False)
    
    rental_price_per_day = Column(Float, nullable=False, default=2.0)
    security_deposit = Column(Float, nullable=False, default=20.0)
    
    condition = Column(Enum(BookCondition), default=BookCondition.GOOD, nullable=False)
    baseline_photo_url = Column(String(500), nullable=True)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    library = relationship("Library", back_populates="inventory")
    book = relationship("Book", back_populates="inventory")

    def __repr__(self):
        return f"<LibraryInventory(library_id={self.library_id}, book_id={self.book_id}, available={self.available_copies}/{self.total_copies})>"
