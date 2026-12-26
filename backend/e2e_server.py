"""Run a disposable API for browser tests. Never use the application database."""
import os
import secrets
import tempfile
from pathlib import Path

import uvicorn


def main():
    with tempfile.TemporaryDirectory(prefix="pustak-browser-") as directory:
        database = Path(directory, "browser.db").resolve()
        os.environ.update({
            "DATABASE_URL": "sqlite:///" + database.as_posix(),
            "SECRET_KEY": secrets.token_urlsafe(48),
            "DEBUG": "true",
            "BACKEND_CORS_ORIGINS": '["http://127.0.0.1:5174"]',
            "FRONTEND_BASE_URL": "http://127.0.0.1:5174",
            "REQUIRE_VERIFIED_EMAIL": "false",
            "PAYMENT_MODE": "simulated",
            "BOOTSTRAP_ADMIN_EMAIL": "browser-admin@pustak.local",
            "BOOTSTRAP_ADMIN_PASSWORD": "BrowserTest123!",
            "SMTP_HOST": "",
        })
        from app.db.session import engine

        if engine.url.get_backend_name() != "sqlite" or Path(engine.url.database).resolve() != database:
            raise RuntimeError("Browser tests require an isolated database")
        try:
            uvicorn.run("app.main:app", host="127.0.0.1", port=8765)
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
