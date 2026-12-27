from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models.book import Book
from app.models.inventory import LibraryInventory
from app.models.library import Library
from seed_demo import CATALOG, LIBRARIES, seed


def test_demo_seed_is_additive_and_repeatable():
    init_db()
    with SessionLocal() as db:
        try:
            first = seed(db, "Test-only-demo-password")
            db.flush()
            counts = (db.query(Book).count(), db.query(Library).count(), db.query(LibraryInventory).count())
            assert len(first) == 6
            assert seed(db, "Different-password") == []
            db.flush()
            assert counts == (db.query(Book).count(), db.query(Library).count(), db.query(LibraryInventory).count())
            assert counts[0] >= len(CATALOG)
            assert counts[1] >= len(LIBRARIES)
        finally:
            db.rollback()
