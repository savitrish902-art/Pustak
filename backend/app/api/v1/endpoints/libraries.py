from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user, require_role
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.library import Library, LibraryStatus
from app.schemas.library import LibraryCreate, LibraryUpdate, LibraryResponse
from app.services.distance_service import calculate_haversine_distance
from pydantic import BaseModel

router = APIRouter(prefix="/libraries", tags=["Libraries"])


class LibraryReview(BaseModel):
    status: LibraryStatus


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
    library = db.query(Library).filter(Library.id == library_id).first()
    if not library:
        raise HTTPException(status_code=404, detail="Library not found.")
    library.status = review.status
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
    library = db.query(Library).filter(Library.owner_id == current_user.id).first()
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library not found.",
        )

    update_data = library_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(library, field, value)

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
