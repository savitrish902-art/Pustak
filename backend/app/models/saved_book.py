from datetime import datetime, timezone
from sqlalchemy import Column, String, ForeignKey, DateTime
from app.db.session import Base


class SavedBook(Base):
    __tablename__ = "saved_books"
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    book_id = Column(String(36), ForeignKey("books.id", ondelete="CASCADE"), primary_key=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
