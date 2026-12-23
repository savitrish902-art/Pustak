from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class BookBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="Title of the book")
    author: str = Field(..., min_length=1, max_length=150, description="Author of the book")
    isbn: str = Field(..., min_length=10, max_length=20, description="ISBN-10 or ISBN-13 identifier")
    genre: Optional[str] = Field(None, max_length=50, description="Book genre or category")
    description: Optional[str] = Field(None, description="Synopsis or description of the book")
    cover_image_url: Optional[str] = Field(None, max_length=500, description="Cover image URL")
    publisher: Optional[str] = Field(None, max_length=100, description="Publisher name")
    publication_year: Optional[int] = Field(None, ge=1000, le=2100, description="Year published")


class BookCreate(BookBase):
    pass


class BookResponse(BookBase):
    id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Detailed stock info from a specific nearby library
class NearbyStockInfo(BaseModel):
    inventory_id: str
    library_id: str
    library_name: str
    library_address: str
    distance_km: float
    available_copies: int
    rental_price_per_day: float
    security_deposit: float
    condition: str


# Consolidated response for a book found in nearby libraries
class BookDiscoveryResponse(BaseModel):
    book: BookResponse
    closest_distance_km: float
    min_rental_price_per_day: float
    min_security_deposit: float
    total_available_copies_nearby: int
    nearby_libraries: List[NearbyStockInfo]
