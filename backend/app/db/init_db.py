from app.db.session import engine, Base
from app.db.session import SessionLocal
from sqlalchemy import inspect, text
from app.core.config import settings
from app.core.security import get_password_hash
from app.models.user import User, UserRole
# Import all models to register their metadata with Base
import app.models  # noqa: F401


def init_db():
    """
    Creates all database tables defined by SQLAlchemy models if they do not exist yet.
    """
    Base.metadata.create_all(bind=engine)
    # create_all does not add columns to an existing database. Keep these additive
    # OTP fields compatible with existing SQLite and PostgreSQL installations.
    rental_columns = {column["name"] for column in inspect(engine).get_columns("rentals")}
    user_columns = {column["name"] for column in inspect(engine).get_columns("users")}
    with engine.begin() as connection:
        if "email_verified_at" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN email_verified_at TIMESTAMP NULL"))
        if "otp_attempts" not in rental_columns:
            connection.execute(text("ALTER TABLE rentals ADD COLUMN otp_attempts INTEGER NOT NULL DEFAULT 0"))
        if "otp_locked_until" not in rental_columns:
            connection.execute(text("ALTER TABLE rentals ADD COLUMN otp_locked_until TIMESTAMP NULL"))
    if settings.BOOTSTRAP_ADMIN_EMAIL and settings.BOOTSTRAP_ADMIN_PASSWORD:
        db = SessionLocal()
        try:
            email = settings.BOOTSTRAP_ADMIN_EMAIL.strip().lower()
            if not db.query(User).filter(User.email == email).first():
                db.add(User(email=email, hashed_password=get_password_hash(settings.BOOTSTRAP_ADMIN_PASSWORD),
                            full_name="PUSTAK Administrator", role=UserRole.ADMIN, is_active=True))
                db.commit()
        finally:
            db.close()


if __name__ == "__main__":
    print("Creating all database tables (Users, Libraries, Books, Inventory)...")
    init_db()
    print("Database tables initialized successfully!")
