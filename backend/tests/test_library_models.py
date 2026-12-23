import pytest
from app.db.session import SessionLocal, Base, engine
from app.models.user import User, UserRole
from app.models.library import Library, LibraryStatus
from app.models.book import Book
from app.models.inventory import LibraryInventory, BookCondition


@pytest.fixture(scope="module", autouse=True)
def setup_tables():
    Base.metadata.create_all(bind=engine)
    yield
    # Cleanup after tests
    db = SessionLocal()
    db.query(LibraryInventory).delete()
    db.query(Book).delete()
    db.query(Library).delete()
    db.query(User).filter(User.email == "owner_model_test@pustak.local").delete()
    db.commit()
    db.close()


def test_library_and_inventory_relationships():
    """
    Test creating a library owner, registering their library, adding a book to the catalog,
    and stocking that book into the library's physical inventory.
    """
    db = SessionLocal()
    try:
        # 1. Create a Library Owner user
        owner = User(
            email="owner_model_test@pustak.local",
            hashed_password="somepasswordhash",
            full_name="Priya Sharma",
            role=UserRole.LIBRARY_OWNER,
            latitude=28.5355,
            longitude=77.3910,
            address="Sector 62, Noida"
        )
        db.add(owner)
        db.commit()
        db.refresh(owner)

        # 2. Create the Library owned by Priya
        library = Library(
            owner_id=owner.id,
            name="Noida Community Library",
            address="Plot 12, Sector 62, Noida",
            phone="+919876543299",
            latitude=28.5355,
            longitude=77.3910,
            status=LibraryStatus.APPROVED
        )
        db.add(library)
        db.commit()
        db.refresh(library)

        assert library.id is not None
        assert library.owner_id == owner.id
        assert library.status == LibraryStatus.APPROVED

        # 3. Create a Book in the Master Catalog
        book = Book(
            title="The Alchemist",
            author="Paulo Coelho",
            isbn="9780062315007",
            genre="Fiction / Philosophy",
            description="A novel about following one's dreams.",
            publisher="HarperOne",
            publication_year=1988
        )
        db.add(book)
        db.commit()
        db.refresh(book)

        assert book.id is not None
        assert book.isbn == "9780062315007"

        # 4. Stock 3 copies of this book in Noida Community Library
        inventory_item = LibraryInventory(
            library_id=library.id,
            book_id=book.id,
            total_copies=3,
            available_copies=3,
            rental_price_per_day=1.5,
            security_deposit=15.0,
            condition=BookCondition.GOOD,
            baseline_photo_url="https://example.com/photos/alchemist_baseline.jpg"
        )
        db.add(inventory_item)
        db.commit()
        db.refresh(inventory_item)

        assert inventory_item.id is not None
        assert inventory_item.available_copies == 3
        assert inventory_item.rental_price_per_day == 1.5

        # 5. Verify Bi-directional Relationships
        assert inventory_item.book.title == "The Alchemist"
        assert inventory_item.library.name == "Noida Community Library"
        assert len(library.inventory) == 1
        assert library.inventory[0].book.author == "Paulo Coelho"

    finally:
        db.close()
