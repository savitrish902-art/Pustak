import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, DateTime
from sqlalchemy.orm import relationship
from app.db.session import Base


class Book(Base):
    """
    Represents a book in the master catalog.
    """
    __tablename__ = "books"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    title = Column(String(200), index=True, nullable=False)
    author = Column(String(150), index=True, nullable=False)
    isbn = Column(String(20), unique=True, index=True, nullable=False)
    genre = Column(String(50), index=True, nullable=True)
    description = Column(Text, nullable=True)
    cover_image_url = Column(String(500), nullable=True)
    publisher = Column(String(100), nullable=True)
    publication_year = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationship to physical copies in libraries
    inventory = relationship("LibraryInventory", back_populates="book", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Book(title='{self.title}', author='{self.author}', isbn='{self.isbn}')>"
