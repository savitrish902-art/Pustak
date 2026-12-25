import hashlib
import hmac
import re

import httpx
from fastapi import HTTPException

from app.core.config import settings


def require_test_mode():
    if settings.PAYMENT_MODE != "razorpay_test" or not (settings.RAZORPAY_TEST_KEY_ID or "").startswith("rzp_test_"):
        raise HTTPException(status_code=503, detail="Razorpay test payments are unavailable.")


def request_gateway(method: str, path: str, data=None):
    require_test_mode()
    try:
        response = httpx.request(method, "https://api.razorpay.com/v1/" + path, json=data,
            auth=(settings.RAZORPAY_TEST_KEY_ID, settings.RAZORPAY_TEST_KEY_SECRET), timeout=15)
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(status_code=502, detail="Payment provider is unavailable. Try again later.")


def create_order(amount_paise: int, receipt: str):
    return request_gateway("POST", "orders", {"amount": amount_paise, "currency": "INR", "receipt": receipt})


def fetch_payment(payment_id: str):
    if not re.fullmatch(r"pay_[A-Za-z0-9]+", payment_id):
        raise HTTPException(status_code=400, detail="Invalid payment ID.")
    return request_gateway("GET", "payments/" + payment_id)


def valid_signature(message: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), signature.encode())
