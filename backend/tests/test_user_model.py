import pytest
from app.db.session import SessionLocal, Base, engine
from app.models.user import User, UserRole


@pytest.fixture(scope="module", autouse=True)
def setup_database():
    """Ensure tables exist before tests run."""
    Base.metadata.create_all(bind=engine)
    yield
    # Cleanup is optional for local dev tests


def test_create_user_in_db():
    """Test creating a reader user and retrieving it from the database."""
    db = SessionLocal()
    try:
        # Check if user already exists
        existing = db.query(User).filter_by(email="reader_test@pustak.local").first()
        if existing:
            db.delete(existing)
            db.commit()

        # Create new test reader
        test_user = User(
            email="reader_test@pustak.local",
            hashed_password="fakehashedpassword123",
            full_name="Aarav Sharma",
            phone="+919876543210",
            role=UserRole.READER,
            latitude=28.6139,
            longitude=77.2090,
            address="Connaught Place, New Delhi"
        )
        db.add(test_user)
        db.commit()
        db.refresh(test_user)

        assert test_user.id is not None
        assert test_user.email == "reader_test@pustak.local"
        assert test_user.role == UserRole.READER
        assert test_user.latitude == 28.6139
        assert test_user.is_active is True

        # Query user back
        retrieved_user = db.query(User).filter_by(email="reader_test@pustak.local").first()
        assert retrieved_user is not None
        assert retrieved_user.full_name == "Aarav Sharma"

        # Cleanup
        db.delete(retrieved_user)
        db.commit()
    finally:
        db.close()
