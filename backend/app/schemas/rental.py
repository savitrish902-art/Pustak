from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.rental import RentalStatus
from app.models.payment import TransactionType, TransactionStatus
from app.schemas.book import BookResponse
from app.schemas.library import LibraryResponse


class RentalCreate(BaseModel):
    inventory_id: str = Field(..., description="ID of the physical book copy in the library")
    rental_days: int = Field(14, ge=3, le=90, description="Rental duration in days")
    delivery_address: str = Field(..., min_length=5, max_length=255, description="Doorstep delivery address")


class RentalInspection(BaseModel):
    damage_fee: float = Field(0, ge=0, description="Damage charge retained from the security deposit")


class TransactionResponse(BaseModel):
    id: str
    amount: float
    type: TransactionType
    status: TransactionStatus
    gateway_reference: str
    payment_method: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RentalResponse(BaseModel):
    id: str
    reader_id: str
    library_id: str
    inventory_id: str
    delivery_partner_id: Optional[str] = None

    rental_days: int
    daily_rate: float
    security_deposit: float
    rental_fee: float
    delivery_fee: float
    total_paid: float

    late_fee: float
    damage_fee: float
    refund_amount: float

    status: RentalStatus
    delivery_address: str

    delivery_otp: Optional[str] = None
    return_otp: Optional[str] = None

    start_date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    returned_date: Optional[datetime] = None
    created_at: datetime

    book_title: Optional[str] = None
    book_author: Optional[str] = None
    library_name: Optional[str] = None

    transactions: List[TransactionResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
