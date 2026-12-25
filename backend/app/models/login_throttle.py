from sqlalchemy import Column, DateTime, Integer, String

from app.db.session import Base


class LoginThrottle(Base):
    __tablename__ = "login_throttles"

    key = Column(String(64), primary_key=True)
    failures = Column(Integer, nullable=False)
    window_started = Column(DateTime, nullable=False, index=True)
    locked_until = Column(DateTime, nullable=True)
