from app.db.session import engine, Base
# Import all models to register their metadata with Base
import app.models  # noqa: F401


def init_db():
    """
    Creates all database tables defined by SQLAlchemy models if they do not exist yet.
    """
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    print("Creating all database tables (Users, Libraries, Books, Inventory)...")
    init_db()
    print("Database tables initialized successfully!")
