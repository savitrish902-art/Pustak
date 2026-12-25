"""Generate rental handover codes without storing new codes in the database."""

import hashlib
import hmac
from typing import Literal

from app.core.config import settings

DERIVED_OTP_MARKER = "v1"
OTPPurpose = Literal["delivery", "return"]


def rental_otp(rental_id: str, purpose: OTPPurpose, stored_value: str) -> str:
    """Resolve a code for a rental, retaining codes on older rentals."""
    if stored_value != DERIVED_OTP_MARKER:
        return stored_value
    message = f"pustak:rental-otp:v1:{rental_id}:{purpose}".encode("utf-8")
    digest = hmac.new(settings.SECRET_KEY.encode("utf-8"), message, hashlib.sha256).digest()
    return str(1000 + int.from_bytes(digest[:8], "big") % 9000)


def verify_rental_otp(rental_id: str, purpose: OTPPurpose, stored_value: str, submitted: str) -> bool:
    return hmac.compare_digest(rental_otp(rental_id, purpose, stored_value), submitted)
