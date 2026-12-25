from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user, require_role
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.library import Library, LibraryStatus
from app.models.rental import Rental, RentalStatus
from app.schemas.library import LibraryCreate, LibraryUpdate, LibraryResponse
from app.services.distance_service import calculate_haversine_distance
from pydantic import BaseModel
from sqlalchemy import select, update

router = APIRouter(prefix="/libraries", tags=["Libraries"])


class LibraryReview(BaseModel):
    status: LibraryStatus
    review_version: str


def snapshot_conditions(library: Library):
    return [getattr(Library, field).is_not_distinct_from(getattr(library, field))
            for field in ("name", "address", "phone", "latitude", "longitude", "status")]


@router.post("/", response_model=LibraryResponse, status_code=status.HTTP_201_CREATED)
def register_library(
    library_in: LibraryCreate,
    current_user: User = Depends(require_role([UserRole.LIBRARY_OWNER])),
    db: Session = Depends(get_db),
):
    """
    Register a new library. Only users with the 'library_owner' role can call this.
    Each library owner can currently register one library.
    """
    # Check if user already owns a library
    existing_library = db.query(Library).filter(Library.owner_id == current_user.id).first()
    if existing_library:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already registered a library.",
        )

    new_library = Library(
        owner_id=current_user.id,
        name=library_in.name,
        address=library_in.address,
        phone=library_in.phone,
        latitude=library_in.latitude,
        longitude=library_in.longitude,
        status=LibraryStatus.PENDING,
    )
    db.add(new_library)
    db.commit()
    db.refresh(new_library)

    return new_library


@router.get("/admin/all", response_model=List[LibraryResponse])
def admin_list_libraries(
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db),
):
    return db.query(Library).order_by(Library.created_at.desc()).all()


@router.put("/admin/{library_id}/status", response_model=LibraryResponse)
def admin_update_library_status(
    library_id: str,
    review: LibraryReview,
    current_user: User = Depends(require_role([UserRole.ADMIN])),
    db: Session = Depends(get_db),
):
    library = db.query(Library).filter(Library.id == library_id).with_for_update().first()
    if not library:
        raise HTTPException(status_code=404, detail="Library not found.")
    if LibraryResponse.model_validate(library).review_version != review.review_version:
        raise HTTPException(status_code=409, detail="Library details changed. Refresh before reviewing.")
    changed = db.execute(update(Library).where(Library.id == library.id, *snapshot_conditions(library))
                         .values(status=review.status).execution_options(synchronize_session=False))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Library details changed. Refresh before reviewing.")
    db.commit()
    db.refresh(library)
    return library


@router.get("/me", response_model=LibraryResponse)
def get_my_library(
    current_user: User = Depends(require_role([UserRole.LIBRARY_OWNER])),
    db: Session = Depends(get_db),
):
    """
    Get the library profile owned by the currently logged-in library owner.
    """
    library = db.query(Library).filter(Library.owner_id == current_user.id).first()
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="You have not registered a library yet.",
        )
    return library


@router.put("/me", response_model=LibraryResponse)
def update_my_library(
    library_in: LibraryUpdate,
    current_user: User = Depends(require_role([UserRole.LIBRARY_OWNER])),
    db: Session = Depends(get_db),
):
    """
    Update the library profile owned by the currently logged-in library owner.
    """
    library = db.query(Library).filter(Library.owner_id == current_user.id).with_for_update().first()
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library not found.",
        )

    update_data = library_in.model_dump(exclude_unset=True)
    material_change = any(field in update_data and update_data[field] != getattr(library, field)
                          for field in ("name", "address", "latitude", "longitude"))
    location_change = any(field in update_data and update_data[field] != getattr(library, field)
                          for field in ("address", "latitude", "longitude"))
    if location_change and db.query(Rental.id).filter(
        Rental.library_id == library.id,
        Rental.status.notin_([RentalStatus.COMPLETED, RentalStatus.CANCELLED]),
    ).first():
        raise HTTPException(status_code=409, detail="Location cannot change while rentals are open.")
    if material_change and library.status == LibraryStatus.APPROVED:
        update_data["status"] = LibraryStatus.PENDING
    if update_data:
        conditions = [Library.id == library.id, *snapshot_conditions(library)]
        if location_change:
            conditions.append(~select(Rental.id).where(
                Rental.library_id == library.id,
                Rental.status.notin_([RentalStatus.COMPLETED, RentalStatus.CANCELLED]),
            ).exists())
        changed = db.execute(update(Library).where(*conditions)
                             .values(**update_data).execution_options(synchronize_session=False))
        if changed.rowcount != 1:
            db.rollback()
            raise HTTPException(status_code=409, detail="Library details changed. Refresh and try again.")

    db.commit()
    db.refresh(library)
    return library


@router.get("/nearby", response_model=List[LibraryResponse])
def get_nearby_libraries(
    latitude: float = Query(..., ge=-90.0, le=90.0, description="Reader's latitude"),
    longitude: float = Query(..., ge=-180.0, le=180.0, description="Reader's longitude"),
    radius_km: float = Query(10.0, gt=0, le=100.0, description="Search radius in kilometers"),
    db: Session = Depends(get_db),
):
    """
    Discover nearby libraries within a given radius (default 10 km)
    calculated using the Haversine formula, sorted from closest to farthest.
    """
    # Fetch all approved libraries
    libraries = db.query(Library).filter(Library.status == LibraryStatus.APPROVED).all()

    nearby_results = []
    for lib in libraries:
        dist = calculate_haversine_distance(latitude, longitude, lib.latitude, lib.longitude)
        if dist <= radius_km:
            lib_response = LibraryResponse.model_validate(lib)
            lib_response.distance_km = dist
            nearby_results.append(lib_response)

    # Sort results by distance ascending (closest first)
    nearby_results.sort(key=lambda x: x.distance_km or 0.0)

    return nearby_results


@router.get("/{library_id}", response_model=LibraryResponse)
def get_library_by_id(library_id: str, db: Session = Depends(get_db)):
    """
    Get public details of a library by its ID.
    """
    library = db.query(Library).filter(Library.id == library_id, Library.status == LibraryStatus.APPROVED).first()
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library not found.",
        )
    return library
