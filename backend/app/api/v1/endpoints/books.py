from typing import List, Optional, Dict, Literal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app.core.dependencies import get_current_active_user
from app.db.session import get_db
from app.models.user import User
from app.models.book import Book
from app.models.library import Library, LibraryStatus
from app.models.inventory import LibraryInventory
from app.schemas.book import (
    BookCreate,
    BookResponse,
    BookDiscoveryResponse,
    NearbyStockInfo,
)
from app.services.distance_service import calculate_haversine_distance

router = APIRouter(prefix="/books", tags=["Books Master Catalog"])


@router.get("/discover", response_model=List[BookDiscoveryResponse])
def discover_nearby_books(
    latitude: float = Query(..., ge=-90.0, le=90.0, description="Reader's latitude"),
    longitude: float = Query(..., ge=-180.0, le=180.0, description="Reader's longitude"),
    radius_km: float = Query(10.0, gt=0, le=100.0, description="Search radius in kilometers"),
    query: Optional[str] = Query(None, max_length=100, description="Search keyword (title, author, or genre)"),
    available_only: bool = Query(True, description="Only show books with available copies for rent"),
    sort: Literal["distance", "price", "title"] = Query("distance"),
    db: Session = Depends(get_db),
):
    """
    Hyper-local book discovery endpoint for Readers:
    Finds books stocked in libraries within 'radius_km' of the reader's GPS coordinates,
    sorted by closest library distance.
    """
    # 1. Fetch approved libraries and filter by distance using Haversine formula
    # A latitude bound safely excludes distant libraries, including near the poles
    # and across the date line. Haversine still determines the final distance.
    latitude_delta = radius_km / 111.0 + 0.01
    approved_libraries = db.query(Library).filter(
        Library.status == LibraryStatus.APPROVED,
        Library.latitude.between(max(-90, latitude - latitude_delta), min(90, latitude + latitude_delta)),
    ).all()
    
    nearby_libraries_map: Dict[str, tuple[Library, float]] = {}
    for lib in approved_libraries:
        dist = calculate_haversine_distance(latitude, longitude, lib.latitude, lib.longitude)
        if dist <= radius_km:
            nearby_libraries_map[lib.id] = (lib, dist)

    if not nearby_libraries_map:
        return []

    # 2. Query inventory items stocked in these nearby libraries
    nearby_lib_ids = list(nearby_libraries_map.keys())
    inv_query = db.query(LibraryInventory).options(joinedload(LibraryInventory.book)).join(Book).filter(
        LibraryInventory.library_id.in_(nearby_lib_ids)
    )

    if available_only:
        inv_query = inv_query.filter(LibraryInventory.available_copies > 0)

    if query:
        inv_query = inv_query.filter(
            or_(
                Book.title.icontains(query, autoescape=True),
                Book.author.icontains(query, autoescape=True),
                Book.isbn.icontains(query, autoescape=True),
                Book.genre.icontains(query, autoescape=True),
            )
        )

    inventory_items = inv_query.all()

    # 3. Group by book to consolidate multi-library stock availability
    books_grouped: Dict[str, dict] = {}
    for item in inventory_items:
        lib, dist = nearby_libraries_map[item.library_id]
        stock_info = NearbyStockInfo(
            inventory_id=item.id,
            library_id=lib.id,
            library_name=lib.name,
            library_address=lib.address,
            distance_km=dist,
            available_copies=item.available_copies,
            rental_price_per_day=item.rental_price_per_day,
            security_deposit=item.security_deposit,
            condition=item.condition.value,
        )

        if item.book_id not in books_grouped:
            books_grouped[item.book_id] = {
                "book": BookResponse.model_validate(item.book),
                "nearby_libraries": [stock_info],
                "total_available": item.available_copies,
            }
        else:
            books_grouped[item.book_id]["nearby_libraries"].append(stock_info)
            books_grouped[item.book_id]["total_available"] += item.available_copies

    # 4. Construct response list
    results: List[BookDiscoveryResponse] = []
    for book_data in books_grouped.values():
        libs = book_data["nearby_libraries"]
        # Sort libraries stocking this book by distance ascending
        libs.sort(key=lambda x: x.distance_km)
        closest_distance = libs[0].distance_km
        min_price = min(x.rental_price_per_day for x in libs)
        min_deposit = min(x.security_deposit for x in libs)

        results.append(
            BookDiscoveryResponse(
                book=book_data["book"],
                closest_distance_km=closest_distance,
                min_rental_price_per_day=min_price,
                min_security_deposit=min_deposit,
                total_available_copies_nearby=book_data["total_available"],
                nearby_libraries=libs,
            )
        )

    # Sort books by closest distance ascending
    if sort == "price":
        results.sort(key=lambda x: (x.min_rental_price_per_day, x.closest_distance_km, x.book.id))
    elif sort == "title":
        results.sort(key=lambda x: (x.book.title.casefold(), x.book.id))
    else:
        results.sort(key=lambda x: (x.closest_distance_km, x.book.title.casefold(), x.book.id))
    return results


@router.get("/", response_model=List[BookResponse])
def search_books(
    query: Optional[str] = Query(None, max_length=100, description="Search by title, author, or ISBN"),
    genre: Optional[str] = Query(None, max_length=50, description="Filter by genre"),
    skip: int = Query(0, ge=0, description="Offset for pagination"),
    limit: int = Query(20, ge=1, le=100, description="Number of results to return"),
    db: Session = Depends(get_db),
):
    """
    Search books in the master catalog by title, author, ISBN, or genre.
    """
    db_query = db.query(Book)

    if query:
        db_query = db_query.filter(
            or_(
                Book.title.icontains(query, autoescape=True),
                Book.author.icontains(query, autoescape=True),
                Book.isbn.icontains(query, autoescape=True),
            )
        )

    if genre:
        db_query = db_query.filter(Book.genre.icontains(genre, autoescape=True))

    books = db_query.order_by(Book.title, Book.id).offset(skip).limit(limit).all()
    return books


@router.post("/", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
def create_book(
    book_in: BookCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Add a book to the master catalog.
    If a book with this ISBN already exists, it returns the existing record.
    """
    existing_book = db.query(Book).filter(Book.isbn == book_in.isbn).first()
    if existing_book:
        return existing_book

    new_book = Book(
        title=book_in.title,
        author=book_in.author,
        isbn=book_in.isbn,
        genre=book_in.genre,
        description=book_in.description,
        cover_image_url=book_in.cover_image_url,
        publisher=book_in.publisher,
        publication_year=book_in.publication_year,
    )
    db.add(new_book)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing_book = db.query(Book).filter(Book.isbn == book_in.isbn).first()
        if existing_book:
            return existing_book
        raise
    db.refresh(new_book)
    return new_book


@router.get("/{book_id}", response_model=BookResponse)
def get_book_by_id(book_id: str, db: Session = Depends(get_db)):
    """
    Retrieve details of a specific book by its ID.
    """
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found.",
        )
    return book
