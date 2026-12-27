from fastapi.testclient import TestClient
from app.main import app
from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models.book import Book
from app.models.user import User
from app.models.saved_book import SavedBook


def test_reading_lists_are_private_and_idempotent():
    init_db()
    client = TestClient(app)
    emails = ["saved-one@pustak.local", "saved-two@pustak.local"]
    book = Book(title="Saved Test", author="Test", isbn="SAVED-TEST-001")
    db = SessionLocal()
    try:
        db.add(book)
        db.commit()
        tokens = []
        for email in emails:
            assert client.post("/api/v1/auth/register", json={
                "email": email, "password": "Password123!", "full_name": "Reader", "role": "reader"
            }).status_code == 201
            token = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"}).json()["access_token"]
            tokens.append({"Authorization": f"Bearer {token}"})
        url = f"/api/v1/saved-books/{book.id}"
        assert client.put(url).status_code == 401
        assert client.put(url, headers=tokens[0]).status_code == 204
        assert client.put(url, headers=tokens[0]).status_code == 204
        assert len(client.get("/api/v1/saved-books/", headers=tokens[0]).json()) == 1
        assert client.get("/api/v1/saved-books/", headers=tokens[1]).json() == []
        assert client.delete(url, headers=tokens[1]).status_code == 204
        assert len(client.get("/api/v1/saved-books/", headers=tokens[0]).json()) == 1
        assert client.delete(url, headers=tokens[0]).status_code == 204
        assert client.get("/api/v1/saved-books/", headers=tokens[0]).json() == []
        assert client.put("/api/v1/saved-books/missing", headers=tokens[0]).status_code == 404
    finally:
        db.query(SavedBook).filter_by(book_id=book.id).delete()
        db.query(User).filter(User.email.in_(emails)).delete(synchronize_session=False)
        db.query(Book).filter_by(isbn="SAVED-TEST-001").delete()
        db.commit()
        db.close()
