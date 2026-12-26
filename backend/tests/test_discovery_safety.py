from fastapi.testclient import TestClient

from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.main import app
from app.models.book import Book
from app.services.distance_service import calculate_haversine_distance


def test_distance_handles_antipodal_points():
    distance = calculate_haversine_distance(45, 0, -45, 180)
    assert 20014 < distance < 20016
    assert calculate_haversine_distance(0, 179.9, 0, -179.9) < 23
    assert calculate_haversine_distance(0, 0, 0, 0) == 0


def test_catalog_search_treats_wildcards_as_text():
    init_db()
    db = SessionLocal()
    books = [
        Book(title="100% Reading", author="Test Author", isbn="TEST-WILDCARD-01"),
        Book(title="100 Reading", author="Test Author", isbn="TEST-WILDCARD-02"),
    ]
    try:
        db.add_all(books)
        db.commit()
        client = TestClient(app)
        result = client.get("/api/v1/books/", params={"query": "100%"})
        assert result.status_code == 200
        assert [book["title"] for book in result.json()] == ["100% Reading"]
        assert client.get("/api/v1/books/", params={"query": "x" * 101}).status_code == 422
        assert client.get("/api/v1/books/discover", params={
            "latitude": 0, "longitude": 0, "query": "x" * 101,
        }).status_code == 422
    finally:
        for book in books:
            db.delete(book)
        db.commit()
        db.close()
