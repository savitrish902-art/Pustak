"""Add fictional local demo data. Run from backend with --apply to write."""
import argparse
import hashlib
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.engine import make_url
from app.core.config import settings
from app.core.security import get_password_hash
from app.db.session import SessionLocal
from app.models import book, inventory, library, user  # register models
from app.models.book import Book
from app.models.inventory import LibraryInventory, BookCondition
from app.models.library import Library, LibraryStatus
from app.models.user import User, UserRole

CATALOG = [
    ("monsoon-postcards", "Monsoon Postcards", "Anaya Mehra", "Fiction", "Letters from three cities bring old friends together during a long rainy season."),
    ("paper-mountains", "Paper Mountains", "Dev Arora", "Adventure", "A mapmaker follows a forgotten trail into the mountain foothills."),
    ("quiet-courtyard", "The Quiet Courtyard", "Mira Sen", "Mystery", "A missing notebook draws a new tenant into the secrets of an old courtyard."),
    ("stars-over-delhi", "Stars Over Delhi", "Kabir Rao", "Science", "An illustrated guide to watching the night sky from the city."),
    ("river-of-stories", "River of Stories", "Leela Shah", "Fiction", "A ferry journey connects the lives of people along a river."),
    ("small-garden", "A Small Garden", "Ira Kapoor", "Nature", "Practical notes on growing a thriving balcony garden."),
    ("clockmakers-map", "The Clockmaker's Map", "Rohan Desai", "Fantasy", "An apprentice discovers a clock that points toward hidden places."),
    ("woven-city", "Woven City", "Tara Nair", "Culture", "A collection of journeys through craft workshops and neighborhood markets."),
    ("focus-notes", "Notes on Focus", "Arjun Bose", "Wellness", "Simple exercises for building a more attentive daily routine."),
    ("ocean-library", "The Ocean Library", "Meera Das", "Adventure", "A young sailor searches for a floating collection of lost journals."),
    ("copper-lantern", "The Copper Lantern", "Neel Sethi", "Mystery", "An antique lantern offers a clue to an unsolved family story."),
    ("spice-trails", "Spice Trails", "Riya Anand", "Food", "A journey through fragrant kitchens and the stories behind their recipes."),
    ("moonlit-platform", "Moonlit Platform", "Asha Verma", "Fiction", "Strangers waiting for the last train share unexpected stories."),
    ("little-inventors", "Little Inventors", "Piya Roy", "Children", "Playful projects introduce young readers to everyday science."),
    ("desert-observatory", "Desert Observatory", "Vihaan Jain", "Science", "A team of young observers studies light in the desert sky."),
    ("letters-from-hills", "Letters from the Hills", "Nisha Malik", "History", "A box of letters reveals the changing life of a hill town."),
]
LIBRARIES = [
    ("courtyard", "Courtyard Reading Room (Demo)", "Connaught Place, New Delhi", 28.615, 77.212),
    ("monsoon", "Monsoon Book House (Demo)", "Lodhi Road, New Delhi", 28.590, 77.226),
    ("blue", "Blue Window Library (Demo)", "Karol Bagh, New Delhi", 28.651, 77.190),
    ("lantern", "Lantern Reading Club (Demo)", "Khan Market, New Delhi", 28.600, 77.227),
]


def seed(session, password):
    created_users = []

    def ensure_user(email, name, role):
        existing = session.query(User).filter_by(email=email).first()
        if existing:
            if existing.role != role:
                raise ValueError(f"Role mismatch for {email}")
            return existing
        account = User(email=email, full_name=name, role=role,
                       hashed_password=get_password_hash(password), is_active=True,
                       email_verified_at=datetime.now(timezone.utc))
        session.add(account)
        session.flush()
        created_users.append(email)
        return account

    ensure_user("reader@demo.pustak.local", "Demo Reader", UserRole.READER)
    ensure_user("courier@demo.pustak.local", "Demo Courier", UserRole.DELIVERY_PARTNER)
    books = []
    for slug, title, author, genre, description in CATALOG:
        isbn = "DEMO-" + hashlib.sha256(slug.encode()).hexdigest()[:12]
        item = session.query(Book).filter_by(isbn=isbn).first()
        if item and item.title != title:
            raise ValueError(f"Catalog identifier collision: {isbn}")
        if not item:
            item = Book(title=title, author=author, isbn=isbn, genre=genre,
                        description=description, cover_image_url=f"/demo-covers/{slug}.svg")
            session.add(item)
            session.flush()
        books.append(item)
    for index, (slug, name, address, lat, lon) in enumerate(LIBRARIES):
        owner = ensure_user(f"{slug}@demo.pustak.local", f"Demo {slug.title()} Owner", UserRole.LIBRARY_OWNER)
        lib = session.query(Library).filter_by(owner_id=owner.id).first()
        if lib and lib.name != name:
            raise ValueError(f"Library collision for {slug}")
        if not lib:
            lib = Library(owner_id=owner.id, name=name, address=address, latitude=lat,
                          longitude=lon, status=LibraryStatus.APPROVED)
            session.add(lib)
            session.flush()
        for position, item in enumerate(books):
            if (position + index) % 4 == 3:
                continue
            exists = session.query(LibraryInventory).filter_by(library_id=lib.id, book_id=item.id).first()
            if not exists:
                copies = 2 + (position + index) % 4
                session.add(LibraryInventory(library_id=lib.id, book_id=item.id,
                            total_copies=copies, available_copies=copies,
                            rental_price_per_day=2.5 + (position % 5) * .5,
                            security_deposit=20 + (position % 4) * 5, condition=BookCondition.GOOD))
    return created_users


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not args.apply:
        print(f"Demo plan: {len(CATALOG)} fictional books, {len(LIBRARIES)} libraries, 6 accounts. Use --apply to add them.")
        return
    url = make_url(settings.DATABASE_URL)
    backend = Path(__file__).resolve().parent
    if not settings.DEBUG or url.get_backend_name() != "sqlite" or not url.database:
        raise SystemExit("Demo seeding requires a local SQLite development database.")
    target = Path(url.database).resolve()
    if target != backend / "pustak.db" or not target.is_file():
        raise SystemExit("Refusing to seed outside the existing backend/pustak.db.")
    backup_dir = backend / "backups"
    backup_dir.mkdir(exist_ok=True)
    backup = backup_dir / ("before-demo-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f") + ".sqlite3")
    source = sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)
    destination = sqlite3.connect(backup)
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()
    password = secrets.token_urlsafe(24)
    with SessionLocal() as session:
        try:
            accounts = seed(session, password)
            session.commit()
        except Exception:
            session.rollback()
            raise
    print(f"Demo data added. Backup: {backup}")
    if accounts:
        print("New local demo accounts:", ", ".join(accounts))
        print("Password for newly created accounts:", password)
    else:
        print("Existing accounts and passwords were left unchanged.")


if __name__ == "__main__":
    main()
