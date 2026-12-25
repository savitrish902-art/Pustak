"""Keep destructive test fixtures away from the application's database."""
import os
import sys
import tempfile
from pathlib import Path

import pytest

_original_database_url = os.environ.get("DATABASE_URL")
_test_directory = tempfile.TemporaryDirectory(prefix="pustak-pytest-")
_test_database = Path(_test_directory.name, "tests.db").resolve()
os.environ["DATABASE_URL"] = "sqlite:///" + _test_database.as_posix()


def pytest_collection_modifyitems(session, config, items):
    # Fail before any test runs if application settings were imported too early.
    from app.db.session import engine

    if engine.url.get_backend_name() != "sqlite" or Path(engine.url.database).resolve() != _test_database:
        raise pytest.UsageError("Refusing to run tests against a non-isolated database.")


def pytest_unconfigure(config):
    session_module = sys.modules.get("app.db.session")
    if session_module is not None:
        session_module.engine.dispose()
    if _original_database_url is None:
        os.environ.pop("DATABASE_URL", None)
    else:
        os.environ["DATABASE_URL"] = _original_database_url
    _test_directory.cleanup()
