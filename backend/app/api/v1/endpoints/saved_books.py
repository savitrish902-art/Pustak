from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.dependencies import require_role
from app.db.session import get_db
from app.models.book import Book
from app.models.saved_book import SavedBook
from app.models.user import User, UserRole
from app.schemas.book import BookResponse

router = APIRouter(prefix="/saved-books", tags=["Reading list"])
reader = require_role([UserRole.READER])


@router.get("/", response_model=list[BookResponse])
def list_saved_books(user: User = Depends(reader), db: Session = Depends(get_db)):
    return (db.query(Book).join(SavedBook, SavedBook.book_id == Book.id)
            .filter(SavedBook.user_id == user.id)
            .order_by(SavedBook.created_at.desc(), Book.id).all())


@router.put("/{book_id}", status_code=204)
def save_book(book_id: str, user: User = Depends(reader), db: Session = Depends(get_db)):
    if not db.get(Book, book_id):
        raise HTTPException(status_code=404, detail="Book not found.")
    if not db.get(SavedBook, (user.id, book_id)):
        db.add(SavedBook(user_id=user.id, book_id=book_id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if not db.get(SavedBook, (user.id, book_id)):
                raise
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/{book_id}", status_code=204)
def remove_book(book_id: str, user: User = Depends(reader), db: Session = Depends(get_db)):
    db.query(SavedBook).filter_by(user_id=user.id, book_id=book_id).delete()
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
