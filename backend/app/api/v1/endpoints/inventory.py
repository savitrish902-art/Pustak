from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import update

from app.core.dependencies import require_role
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.library import Library, LibraryStatus
from app.models.book import Book
from app.models.inventory import LibraryInventory
from app.schemas.inventory import InventoryCreate, InventoryUpdate, InventoryResponse

router = APIRouter(prefix="/inventory", tags=["Library Inventory"])


@router.post("/", response_model=InventoryResponse, status_code=status.HTTP_201_CREATED)
def add_book_to_library_inventory(
    inventory_in: InventoryCreate,
    current_user: User = Depends(require_role([UserRole.LIBRARY_OWNER])),
    db: Session = Depends(get_db),
):
    """
    Stock physical book copies into the logged-in library owner's library.
    """
    # 1. Fetch library owned by this user
    library = db.query(Library).filter(Library.owner_id == current_user.id).first()
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="You must register a library before adding books to inventory.",
        )

    # 2. Verify book exists in master catalog
    book = db.query(Book).filter(Book.id == inventory_in.book_id).first()
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found in master catalog.",
        )

    # 3. Check if this book is already stocked in this library
    existing_inventory = (
        db.query(LibraryInventory)
        .filter(
            LibraryInventory.library_id == library.id,
            LibraryInventory.book_id == book.id,
        )
        .first()
    )
    if existing_inventory:
        # Increment total & available copies
        existing_inventory.total_copies += inventory_in.total_copies
        existing_inventory.available_copies += inventory_in.total_copies
        existing_inventory.rental_price_per_day = inventory_in.rental_price_per_day
        existing_inventory.security_deposit = inventory_in.security_deposit
        if inventory_in.baseline_photo_url:
            existing_inventory.baseline_photo_url = inventory_in.baseline_photo_url
        db.commit()
        db.refresh(existing_inventory)
        return existing_inventory

    # 4. Create new inventory entry
    new_inventory = LibraryInventory(
        library_id=library.id,
        book_id=book.id,
        total_copies=inventory_in.total_copies,
        available_copies=inventory_in.total_copies,
        rental_price_per_day=inventory_in.rental_price_per_day,
        security_deposit=inventory_in.security_deposit,
        condition=inventory_in.condition,
        baseline_photo_url=inventory_in.baseline_photo_url,
    )
    db.add(new_inventory)
    db.commit()
    db.refresh(new_inventory)
    return new_inventory


@router.get("/my-library", response_model=List[InventoryResponse])
def get_my_library_inventory(
    current_user: User = Depends(require_role([UserRole.LIBRARY_OWNER])),
    db: Session = Depends(get_db),
):
    """
    Get all books and stock details in the logged-in library owner's library.
    """
    library = db.query(Library).filter(Library.owner_id == current_user.id).first()
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="You have not registered a library yet.",
        )

    items = db.query(LibraryInventory).filter(LibraryInventory.library_id == library.id).all()
    return items


@router.put("/{inventory_id}", response_model=InventoryResponse)
def update_inventory_item(
    inventory_id: str,
    item_in: InventoryUpdate,
    current_user: User = Depends(require_role([UserRole.LIBRARY_OWNER])),
    db: Session = Depends(get_db),
):
    """
    Update stock copies, pricing, or condition for an inventory item.
    """
    library = db.query(Library).filter(Library.owner_id == current_user.id).first()
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library not found.",
        )

    inventory_item = (
        db.query(LibraryInventory)
        .filter(
            LibraryInventory.id == inventory_id,
            LibraryInventory.library_id == library.id,
        )
        .first()
    )
    if not inventory_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory item not found in your library.",
        )

    update_data = item_in.model_dump(exclude_unset=True)
    proposed_total = update_data.get("total_copies", inventory_item.total_copies)
    copies_on_loan = inventory_item.total_copies - inventory_item.available_copies
    if proposed_total < copies_on_loan:
        raise HTTPException(status_code=400, detail="Total copies cannot be lower than the number currently rented.")
    proposed_available = proposed_total - copies_on_loan
    if "available_copies" in update_data and update_data["available_copies"] != proposed_available:
        raise HTTPException(status_code=400, detail="Available copies are calculated from total copies and current rentals.")
    update_data["available_copies"] = proposed_available
    changed = db.execute(update(LibraryInventory).where(
        LibraryInventory.id == inventory_id,
        LibraryInventory.total_copies == inventory_item.total_copies,
        LibraryInventory.available_copies == inventory_item.available_copies,
    ).values(**update_data).execution_options(synchronize_session=False))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock changed. Refresh and try again.")
    db.commit()
    db.refresh(inventory_item)
    return inventory_item


@router.delete("/{inventory_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_inventory_item(
    inventory_id: str,
    current_user: User = Depends(require_role([UserRole.LIBRARY_OWNER])),
    db: Session = Depends(get_db),
):
    """
    Remove a book from the library shelf.
    """
    library = db.query(Library).filter(Library.owner_id == current_user.id).first()
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library not found.",
        )

    inventory_item = (
        db.query(LibraryInventory)
        .filter(
            LibraryInventory.id == inventory_id,
            LibraryInventory.library_id == library.id,
        )
        .first()
    )
    if not inventory_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory item not found.",
        )

    from app.models.rental import Rental
    if db.query(Rental.id).filter(Rental.inventory_id == inventory_id).first():
        raise HTTPException(status_code=409, detail="Inventory with rental history cannot be deleted.")
    db.delete(inventory_item)
    db.commit()
    return None


@router.get("/library/{library_id}", response_model=List[InventoryResponse])
def get_public_library_inventory(library_id: str, db: Session = Depends(get_db)):
    """
    Public endpoint: View all books stocked in a specific library.
    """
    library = db.query(Library).filter(Library.id == library_id, Library.status == LibraryStatus.APPROVED).first()
    if not library:
        raise HTTPException(status_code=404, detail="Approved library not found.")
    items = db.query(LibraryInventory).filter(LibraryInventory.library_id == library_id).all()
    return items
