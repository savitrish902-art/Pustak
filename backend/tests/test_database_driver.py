from sqlalchemy.engine import make_url

from app.db.session import database_url_with_driver


def test_postgres_driver_is_explicit():
    assert make_url(database_url_with_driver("postgresql://user:pass@localhost/db")).drivername == "postgresql+psycopg2"
    assert database_url_with_driver("sqlite:///test.db") == "sqlite:///test.db"
    assert database_url_with_driver("postgresql+psycopg://user:pass@localhost/db").startswith("postgresql+psycopg://")
