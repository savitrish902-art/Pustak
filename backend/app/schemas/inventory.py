from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.models.inventory import BookCondition
from app.schemas.book import BookResponse


class InventoryCreate(BaseModel):
    book_id: str = Field(..., description="ID of the book in the master catalog")
    total_copies: int = Field(1, ge=1, description="Total physical copies available to rent")
    rental_price_per_day: float = Field(..., gt=0.0, description="Rental fee per day")
    security_deposit: float = Field(..., ge=0.0, description="Refundable security deposit")
    condition: BookCondition = Field(BookCondition.GOOD, description="Condition of the books")
    baseline_photo_url: Optional[str] = Field(None, max_length=500, description="Baseline photo for damage verification")


class InventoryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    total_copies: Optional[int] = Field(None, ge=1)
    available_copies: Optional[int] = Field(None, ge=0)
    rental_price_per_day: Optional[float] = Field(None, gt=0.0)
    security_deposit: Optional[float] = Field(None, ge=0.0)
    condition: Optional[BookCondition] = None
    baseline_photo_url: Optional[str] = Field(None, max_length=500)

    @model_validator(mode="after")
    def reject_null_values(self):
        for field in self.model_fields_set - {"baseline_photo_url"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        return self


class InventoryResponse(BaseModel):
    id: str
    library_id: str
    book_id: str
    total_copies: int
    available_copies: int
    rental_price_per_day: float
    security_deposit: float
    condition: BookCondition
    baseline_photo_url: Optional[str] = None
    created_at: datetime
    book: BookResponse

    model_config = ConfigDict(from_attributes=True)
