from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user, require_role
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.library import Library
from app.models.inventory import LibraryInventory
from app.models.rental import Rental, RentalStatus
from app.models.payment import Transaction, TransactionType, TransactionStatus
from app.schemas.rental import RentalCreate, RentalResponse

router = APIRouter(prefix="/rentals", tags=["Rentals & Orders"])


def format_rental_response(rental: Rental, include_otps: bool = True) -> RentalResponse:
    """Helper to populate book and library display metadata on rental response.
    Set include_otps=False when returning rental data to roles that must not see OTPs
    (such as delivery partners).
    """
    res = RentalResponse.model_validate(rental)
    if not include_otps:
        res.delivery_otp = None
        res.return_otp = None
    if rental.inventory and rental.inventory.book:
        res.book_title = rental.inventory.book.title
        res.book_author = rental.inventory.book.author
    if rental.library:
        res.library_name = rental.library.name
    return res


@router.post("/", response_model=RentalResponse, status_code=status.HTTP_201_CREATED)
def place_rental_order(
    rental_in: RentalCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Reader rents a book from a library:
    1. Verifies physical copy availability.
    2. Decrements available copies on the library shelf.
    3. Calculates transparent rental fee, refundable deposit, and delivery fee.
    4. Simulates instant payment and records transaction.
    5. Generates secure 4-digit Delivery OTP and Return OTP.
    """
    # 1. Fetch inventory item
    inventory = (
        db.query(LibraryInventory)
        .filter(LibraryInventory.id == rental_in.inventory_id)
        .first()
    )
    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book inventory not found.",
        )

    # 2. Check stock availability
    if inventory.available_copies <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="All copies of this book are currently rented out.",
        )

    # 3. Calculate transparent pricing
    daily_rate = inventory.rental_price_per_day
    rental_fee = round(daily_rate * rental_in.rental_days, 2)
    security_deposit = round(inventory.security_deposit, 2)
    delivery_fee = 30.0  # Flat doorstep delivery fee
    total_paid = round(rental_fee + security_deposit + delivery_fee, 2)

    # 4. Decrement available copies on library shelf
    inventory.available_copies -= 1

    # 5. Create Rental record
    new_rental = Rental(
        reader_id=current_user.id,
        library_id=inventory.library_id,
        inventory_id=inventory.id,
        rental_days=rental_in.rental_days,
        daily_rate=daily_rate,
        security_deposit=security_deposit,
        rental_fee=rental_fee,
        delivery_fee=delivery_fee,
        total_paid=total_paid,
        status=RentalStatus.REQUESTED,
        delivery_address=rental_in.delivery_address,
    )
    db.add(new_rental)
    db.flush()  # Flush to get new_rental.id

    # 6. Record Simulated Payment Transaction
    payment_transaction = Transaction(
        rental_id=new_rental.id,
        user_id=current_user.id,
        amount=total_paid,
        type=TransactionType.INITIAL_PAYMENT,
        status=TransactionStatus.SUCCESS,
        payment_method="simulated_gateway",
    )
    db.add(payment_transaction)

    db.commit()
    db.refresh(new_rental)

    return format_rental_response(new_rental)


@router.get("/my-rentals", response_model=List[RentalResponse])
def get_my_rentals(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get all rental orders placed by the currently logged-in reader.
    """
    rentals = (
        db.query(Rental)
        .filter(Rental.reader_id == current_user.id)
        .order_by(Rental.created_at.desc())
        .all()
    )
    return [format_rental_response(r, include_otps=True) for r in rentals]


@router.get("/library-orders", response_model=List[RentalResponse])
def get_library_orders(
    current_user: User = Depends(require_role([UserRole.LIBRARY_OWNER])),
    db: Session = Depends(get_db),
):
    """
    Get all rental orders placed for the logged-in library owner's library.
    """
    library = db.query(Library).filter(Library.owner_id == current_user.id).first()
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library not found.",
        )

    rentals = (
        db.query(Rental)
        .filter(Rental.library_id == library.id)
        .order_by(Rental.created_at.desc())
        .all()
    )
    return [format_rental_response(r, include_otps=False) for r in rentals]


@router.put("/{rental_id}/confirm", response_model=RentalResponse)
def confirm_and_pack_rental(
    rental_id: str,
    current_user: User = Depends(require_role([UserRole.LIBRARY_OWNER])),
    db: Session = Depends(get_db),
):
    """
    Library owner confirms the rental order and marks the book as packed for delivery dispatch.
    """
    library = db.query(Library).filter(Library.owner_id == current_user.id).first()
    if not library:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library not found.",
        )

    rental = (
        db.query(Rental)
        .filter(Rental.id == rental_id, Rental.library_id == library.id)
        .first()
    )
    if not rental:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rental order not found.",
        )

    if rental.status != RentalStatus.REQUESTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot confirm order in status '{rental.status}'.",
        )

    rental.status = RentalStatus.CONFIRMED
    db.commit()
    db.refresh(rental)

    return format_rental_response(rental, include_otps=False)


@router.get("/{rental_id}", response_model=RentalResponse)
def get_rental_by_id(
    rental_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get details of a specific rental order.
    """
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    if not rental:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rental order not found.",
        )

    # Security check: only reader, library owner, or admin can view
    if (
        rental.reader_id != current_user.id
        and rental.library.owner_id != current_user.id
        and current_user.role != UserRole.ADMIN
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this rental order.",
        )

    return format_rental_response(
        rental,
        include_otps=(rental.reader_id == current_user.id or current_user.role == UserRole.ADMIN),
    )
