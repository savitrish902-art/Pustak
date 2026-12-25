from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user, require_role
from app.core.config import settings
from app.core.otp import rental_otp
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.library import Library, LibraryStatus
from app.models.inventory import LibraryInventory
from app.models.rental import Rental, RentalStatus
from app.models.payment import Transaction, TransactionType, TransactionStatus
from app.models.payment_order import PaymentOrder
from app.schemas.rental import RentalCreate, RentalResponse, RentalInspection
from app.services.notifications import notify_rental
from sqlalchemy import update

router = APIRouter(prefix="/rentals", tags=["Rentals & Orders"])


def format_rental_response(rental: Rental, include_otps: bool = True) -> RentalResponse:
    """Helper to populate book and library display metadata on rental response.
    Set include_otps=False when returning rental data to roles that must not see OTPs
    (such as delivery partners).
    """
    res = RentalResponse.model_validate(rental)
    res.delivery_otp = None
    res.return_otp = None
    if include_otps and rental.status in (RentalStatus.REQUESTED, RentalStatus.CONFIRMED, RentalStatus.OUT_FOR_DELIVERY):
        res.delivery_otp = rental_otp(rental.id, "delivery", rental.delivery_otp)
    if include_otps and rental.status == RentalStatus.RETURN_REQUESTED:
        res.return_otp = rental_otp(rental.id, "return", rental.return_otp)
    if rental.inventory and rental.inventory.book:
        res.book_title = rental.inventory.book.title
        res.book_author = rental.inventory.book.author
    if rental.library:
        res.library_name = rental.library.name
    return res


@router.post("/", response_model=RentalResponse, status_code=status.HTTP_201_CREATED)
def place_rental_order(
    rental_in: RentalCreate,
    current_user: User = Depends(require_role([UserRole.READER])),
    db: Session = Depends(get_db),
):
    if settings.PAYMENT_MODE != "simulated":
        raise HTTPException(status_code=409, detail="Use the payment checkout to place a rental.")
    rental = build_rental(db, current_user, rental_in)
    db.commit()
    db.refresh(rental)
    return format_rental_response(rental)


def build_rental(db: Session, current_user: User, rental_in: RentalCreate,
                 payment_id: str | None = None, expected_paise: int | None = None) -> Rental:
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
    library = db.query(Library).filter(Library.id == inventory.library_id).with_for_update().first()
    if not library or library.status != LibraryStatus.APPROVED:
        raise HTTPException(status_code=400, detail="This library is not approved for rentals.")

    # Reserve stock atomically so concurrent checkouts cannot oversell.
    stock_update = db.execute(
        update(LibraryInventory)
        .where(LibraryInventory.id == inventory.id, LibraryInventory.available_copies > 0,
               LibraryInventory.library_id.in_(db.query(Library.id).filter(Library.status == LibraryStatus.APPROVED)))
        .values(available_copies=LibraryInventory.available_copies - 1)
    )
    if stock_update.rowcount != 1:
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
    if expected_paise is not None and round(total_paid * 100) != expected_paise:
        raise HTTPException(status_code=409, detail="Rental price changed during checkout.")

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
        payment_method="razorpay_test" if payment_id else "simulated_gateway",
        **({"gateway_reference": payment_id} if payment_id else {}),
    )
    db.add(payment_transaction)
    notify_rental(db, new_rental, RentalStatus.REQUESTED)

    return new_rental


def refund_record_fields(db: Session, rental_id: str) -> dict:
    order = db.query(PaymentOrder).filter(PaymentOrder.rental_id == rental_id).first()
    if order:
        return {"status": TransactionStatus.PENDING, "payment_method": "razorpay_test",
                "gateway_reference": f"pending_{order.provider_payment_id}"}
    return {"status": TransactionStatus.SUCCESS, "payment_method": "simulated_gateway"}


@router.post("/{rental_id}/request-return", response_model=RentalResponse)
def request_rental_return(
    rental_id: str,
    current_user: User = Depends(require_role([UserRole.READER])),
    db: Session = Depends(get_db),
):
    rental = db.query(Rental).filter(Rental.id == rental_id, Rental.reader_id == current_user.id).first()
    if not rental:
        raise HTTPException(status_code=404, detail="Rental order not found.")
    if rental.status != RentalStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Only active rentals can be returned.")
    changed = db.execute(update(Rental).where(Rental.id == rental_id, Rental.status == RentalStatus.ACTIVE)
                         .values(status=RentalStatus.RETURN_REQUESTED))
    if changed.rowcount != 1:
        raise HTTPException(status_code=400, detail="Rental is no longer active.")
    notify_rental(db, rental, RentalStatus.RETURN_REQUESTED)
    db.commit()
    db.refresh(rental)
    return format_rental_response(rental, include_otps=True)


@router.post("/{rental_id}/cancel", response_model=RentalResponse)
def cancel_rental(
    rental_id: str,
    current_user: User = Depends(require_role([UserRole.READER])),
    db: Session = Depends(get_db),
):
    rental = db.query(Rental).filter(Rental.id == rental_id, Rental.reader_id == current_user.id).first()
    if not rental:
        raise HTTPException(status_code=404, detail="Rental order not found.")
    if rental.status not in (RentalStatus.REQUESTED, RentalStatus.CONFIRMED):
        raise HTTPException(status_code=400, detail="Only orders awaiting pickup can be cancelled.")
    changed = db.execute(update(Rental).where(
        Rental.id == rental_id, Rental.reader_id == current_user.id,
        Rental.status.in_([RentalStatus.REQUESTED, RentalStatus.CONFIRMED]),
    ).values(status=RentalStatus.CANCELLED))
    if changed.rowcount != 1:
        raise HTTPException(status_code=400, detail="Order is no longer eligible for cancellation.")
    db.execute(update(LibraryInventory).where(LibraryInventory.id == rental.inventory_id)
               .values(available_copies=LibraryInventory.available_copies + 1))
    db.add(Transaction(rental_id=rental.id, user_id=current_user.id, amount=rental.total_paid,
                       type=TransactionType.DEPOSIT_REFUND, **refund_record_fields(db, rental.id)))
    notify_rental(db, rental, RentalStatus.CANCELLED)
    db.commit()
    db.refresh(rental)
    return format_rental_response(rental, include_otps=False)


@router.post("/{rental_id}/complete-return", response_model=RentalResponse)
def complete_rental_return(
    rental_id: str,
    inspection: RentalInspection,
    current_user: User = Depends(require_role([UserRole.LIBRARY_OWNER])),
    db: Session = Depends(get_db),
):
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    if not rental or rental.library.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Rental order not found.")
    if rental.status != RentalStatus.RETURNED:
        raise HTTPException(status_code=400, detail="Book must be received before inspection.")
    if inspection.damage_fee > rental.security_deposit:
        raise HTTPException(status_code=400, detail="Damage charge cannot exceed the security deposit.")

    claimed = db.execute(update(Rental).where(Rental.id == rental_id, Rental.status == RentalStatus.RETURNED)
                         .values(status=RentalStatus.COMPLETED))
    if claimed.rowcount != 1:
        raise HTTPException(status_code=400, detail="Return inspection was already completed.")

    late_fee = 0.0
    if rental.due_date and rental.returned_date:
        due = rental.due_date.replace(tzinfo=rental.returned_date.tzinfo) if rental.due_date.tzinfo is None else rental.due_date
        late_fee = min(max(0, (rental.returned_date - due).days) * rental.daily_rate, rental.security_deposit - inspection.damage_fee)
    rental.damage_fee = round(inspection.damage_fee, 2)
    rental.late_fee = round(late_fee, 2)
    rental.refund_amount = round(max(0, rental.security_deposit - rental.damage_fee - rental.late_fee), 2)
    db.add(Transaction(rental_id=rental.id, user_id=rental.reader_id, amount=rental.refund_amount,
                       type=TransactionType.DEPOSIT_REFUND, **refund_record_fields(db, rental.id)))
    if rental.late_fee:
        db.add(Transaction(rental_id=rental.id, user_id=rental.reader_id, amount=rental.late_fee,
                           type=TransactionType.LATE_FEE_DEDUCTION, status=TransactionStatus.SUCCESS))
    if rental.damage_fee:
        db.add(Transaction(rental_id=rental.id, user_id=rental.reader_id, amount=rental.damage_fee,
                           type=TransactionType.DAMAGE_DEDUCTION, status=TransactionStatus.SUCCESS))
    restored = db.execute(update(LibraryInventory).where(
        LibraryInventory.id == rental.inventory_id,
        LibraryInventory.available_copies < LibraryInventory.total_copies,
    ).values(available_copies=LibraryInventory.available_copies + 1))
    if restored.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock needs review before completing this return.")
    notify_rental(db, rental, RentalStatus.COMPLETED)
    db.commit()
    db.refresh(rental)
    return format_rental_response(rental, include_otps=False)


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

    changed = db.execute(update(Rental).where(Rental.id == rental_id, Rental.status == RentalStatus.REQUESTED)
                         .values(status=RentalStatus.CONFIRMED))
    if changed.rowcount != 1:
        raise HTTPException(status_code=409, detail="Order status changed. Refresh and try again.")
    notify_rental(db, rental, RentalStatus.CONFIRMED)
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
