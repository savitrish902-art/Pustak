from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.library import LibraryStatus


# Base schema with shared library properties
class LibraryBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150, description="Name of the library")
    address: str = Field(..., min_length=5, max_length=255, description="Physical address of the library")
    phone: Optional[str] = Field(None, max_length=20, description="Contact phone number")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="GPS Latitude (-90 to +90)")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="GPS Longitude (-180 to +180)")


# Schema for creating a new library
class LibraryCreate(LibraryBase):
    pass


# Schema for updating an existing library
class LibraryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    address: Optional[str] = Field(None, min_length=5, max_length=255)
    phone: Optional[str] = Field(None, max_length=20)
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)


# Schema for returning library details
class LibraryResponse(LibraryBase):
    id: str
    owner_id: str
    status: LibraryStatus
    created_at: datetime
    distance_km: Optional[float] = None  # Populated when querying nearby libraries

    model_config = ConfigDict(from_attributes=True)
