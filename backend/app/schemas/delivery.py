from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.schemas.rental import RentalResponse


class OTPVerifyPayload(BaseModel):
    otp_code: str = Field(..., min_length=4, max_length=6, description="4-digit OTP provided by reader")


class DeliveryTaskResponse(BaseModel):
    rental_id: str
    book_title: str
    book_author: str
    library_name: str
    library_address: str
    delivery_address: str
    rental_days: int
    payout_amount: float
    status: str
    created_at: datetime
