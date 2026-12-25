from datetime import datetime
from typing import Optional
import hashlib
import json
from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator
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
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    name: Optional[str] = Field(None, min_length=2, max_length=150)
    address: Optional[str] = Field(None, min_length=5, max_length=255)
    phone: Optional[str] = Field(None, max_length=20)
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)

    @field_validator("name", "address", "phone", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_fields(self):
        for field in self.model_fields_set - {"phone"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        if ("latitude" in self.model_fields_set) != ("longitude" in self.model_fields_set):
            raise ValueError("Provide both latitude and longitude.")
        return self


# Schema for returning library details
class LibraryResponse(LibraryBase):
    id: str
    owner_id: str
    status: LibraryStatus
    created_at: datetime
    distance_km: Optional[float] = None  # Populated when querying nearby libraries

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def review_version(self) -> str:
        snapshot = [self.id, self.name, self.address, self.phone, self.latitude, self.longitude, self.status.value]
        return hashlib.sha256(json.dumps(snapshot, separators=(",", ":")).encode()).hexdigest()
