from datetime import datetime, timezone, timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_role
from app.core.otp import verify_rental_otp
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.rental import Rental, RentalStatus
from app.schemas.rental import RentalResponse
from app.schemas.delivery import OTPVerifyPayload, DeliveryTaskResponse
from app.api.v1.endpoints.rentals import format_rental_response
from app.services.notifications import notify_rental
from sqlalchemy import update
from sqlalchemy import case

router = APIRouter(prefix="/deliveries", tags=["Delivery Partner Dispatches"])
OTP_MAX_ATTEMPTS = 5
OTP_LOCK_MINUTES = 10


def ensure_otp_not_locked(rental: Rental):
    locked_until = rental.otp_locked_until
    if locked_until:
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > datetime.now(timezone.utc):
            raise HTTPException(status_code=429, detail="Too many OTP attempts. Try again later.")


def record_bad_otp(db: Session, rental: Rental):
    locked_until = datetime.now(timezone.utc) + timedelta(minutes=OTP_LOCK_MINUTES)
    db.execute(update(Rental).where(Rental.id == rental.id).values(
        otp_attempts=Rental.otp_attempts + 1,
        otp_locked_until=case((Rental.otp_attempts + 1 >= OTP_MAX_ATTEMPTS, locked_until), else_=Rental.otp_locked_until),
    ))
    db.commit()


@router.get("/available", response_model=List[DeliveryTaskResponse])
def get_available_delivery_tasks(
    current_user: User = Depends(require_role([UserRole.DELIVERY_PARTNER])),
    db: Session = Depends(get_db),
):
    """
    List all rental orders packed by libraries and waiting for delivery pickup.
    Only users with role 'delivery_partner' can view this.
    """
    confirmed_rentals = (
        db.query(Rental)
        .filter(Rental.status == RentalStatus.CONFIRMED)
        .order_by(Rental.created_at.asc())
        .all()
    )

    tasks: List[DeliveryTaskResponse] = []
    for r in confirmed_rentals:
        tasks.append(
            DeliveryTaskResponse(
                rental_id=r.id,
                book_title=r.inventory.book.title if r.inventory and r.inventory.book else "Book",
                book_author=r.inventory.book.author if r.inventory and r.inventory.book else "",
                library_name=r.library.name if r.library else "Library",
                library_address=r.library.address if r.library else "",
                delivery_address=r.delivery_address,
                rental_days=r.rental_days,
                payout_amount=r.delivery_fee,  # Delivery partner earns the flat delivery fee
                status=r.status.value,
                created_at=r.created_at,
            )
        )
    return tasks


@router.post("/{rental_id}/accept", response_model=RentalResponse)
def accept_and_pickup_delivery(
    rental_id: str,
    current_user: User = Depends(require_role([UserRole.DELIVERY_PARTNER])),
    db: Session = Depends(get_db),
):
    """
    Delivery partner accepts the task and confirms pickup from the library.
    Order status moves from 'confirmed' to 'out_for_delivery'.
    """
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    if not rental:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rental order not found.",
        )

    claimed = db.execute(update(Rental).where(Rental.id == rental_id, Rental.status == RentalStatus.CONFIRMED)
                         .values(status=RentalStatus.OUT_FOR_DELIVERY, delivery_partner_id=current_user.id))
    if claimed.rowcount != 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot pick up order in status '{rental.status}'.",
        )

    notify_rental(db, rental, RentalStatus.OUT_FOR_DELIVERY)
    db.commit()
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    db.refresh(rental)

    return format_rental_response(rental, include_otps=False)


@router.post("/{rental_id}/verify-otp", response_model=RentalResponse)
def verify_doorstep_otp(
    rental_id: str,
    payload: OTPVerifyPayload,
    current_user: User = Depends(require_role([UserRole.DELIVERY_PARTNER])),
    db: Session = Depends(get_db),
):
    """
    Delivery partner enters Reader's 4-digit Delivery OTP at the reader's doorstep:
    1. Cryptographically verifies OTP against rental.delivery_otp.
    2. Activates the rental loan (status: 'active').
    3. Starts the reading timer (start_date = now, due_date = now + rental_days).
    """
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    if not rental:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rental order not found.",
        )

    if rental.status != RentalStatus.OUT_FOR_DELIVERY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Order must be 'out_for_delivery' to verify OTP. Current status: '{rental.status}'.",
        )

    if rental.delivery_partner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned to this delivery order.",
        )

    ensure_otp_not_locked(rental)

    # Verify 4-digit OTP match
    if not verify_rental_otp(rental.id, "delivery", rental.delivery_otp, payload.otp_code):
        record_bad_otp(db, rental)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Delivery OTP code. Please ask the reader for the 4-digit code shown in their app.",
        )

    # OTP Verified: Activate the rental loan!
    now = datetime.now(timezone.utc)
    activated = db.execute(update(Rental).where(
        Rental.id == rental_id, Rental.status == RentalStatus.OUT_FOR_DELIVERY,
        Rental.delivery_partner_id == current_user.id,
    ).values(status=RentalStatus.ACTIVE, start_date=now, due_date=now + timedelta(days=rental.rental_days)))
    if activated.rowcount != 1:
        raise HTTPException(status_code=400, detail="Delivery was already completed.")
    db.execute(update(Rental).where(Rental.id == rental_id).values(otp_attempts=0, otp_locked_until=None))

    notify_rental(db, rental, RentalStatus.ACTIVE)
    db.commit()
    db.refresh(rental)

    return format_rental_response(rental, include_otps=False)


@router.get("/active-run", response_model=List[RentalResponse])
def get_my_active_deliveries(
    current_user: User = Depends(require_role([UserRole.DELIVERY_PARTNER])),
    db: Session = Depends(get_db),
):
    """
    Get current deliveries that are out for delivery.
    """
    rentals = (
        db.query(Rental)
        .filter(
            Rental.status == RentalStatus.OUT_FOR_DELIVERY,
            Rental.delivery_partner_id == current_user.id,
        )
        .all()
    )
    return [format_rental_response(r, include_otps=False) for r in rentals]


@router.get("/returns/available", response_model=List[DeliveryTaskResponse])
def get_available_return_tasks(
    current_user: User = Depends(require_role([UserRole.DELIVERY_PARTNER])),
    db: Session = Depends(get_db),
):
    rentals = db.query(Rental).filter(Rental.status == RentalStatus.RETURN_REQUESTED).order_by(Rental.created_at.asc()).all()
    return [DeliveryTaskResponse(
        rental_id=r.id,
        book_title=r.inventory.book.title if r.inventory and r.inventory.book else "Book",
        book_author=r.inventory.book.author if r.inventory and r.inventory.book else "",
        library_name=r.library.name if r.library else "Library",
        library_address=r.library.address if r.library else "",
        delivery_address=r.delivery_address,
        rental_days=r.rental_days,
        payout_amount=r.delivery_fee,
        status=r.status.value,
        created_at=r.created_at,
    ) for r in rentals]


@router.post("/{rental_id}/accept-return", response_model=RentalResponse)
def accept_return(
    rental_id: str,
    current_user: User = Depends(require_role([UserRole.DELIVERY_PARTNER])),
    db: Session = Depends(get_db),
):
    claimed = db.execute(update(Rental).where(Rental.id == rental_id, Rental.status == RentalStatus.RETURN_REQUESTED)
                         .values(status=RentalStatus.RETURN_IN_TRANSIT, delivery_partner_id=current_user.id))
    if claimed.rowcount != 1:
        raise HTTPException(status_code=400, detail="Return task is unavailable.")
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    notify_rental(db, rental, RentalStatus.RETURN_IN_TRANSIT)
    db.commit()
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    return format_rental_response(rental, include_otps=False)


@router.post("/{rental_id}/verify-return-otp", response_model=RentalResponse)
def verify_return_otp(
    rental_id: str,
    payload: OTPVerifyPayload,
    current_user: User = Depends(require_role([UserRole.DELIVERY_PARTNER])),
    db: Session = Depends(get_db),
):
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    if not rental:
        raise HTTPException(status_code=404, detail="Rental order not found.")
    if rental.status != RentalStatus.RETURN_IN_TRANSIT or rental.delivery_partner_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not assigned to this return.")
    ensure_otp_not_locked(rental)
    if not verify_rental_otp(rental.id, "return", rental.return_otp, payload.otp_code):
        record_bad_otp(db, rental)
        raise HTTPException(status_code=400, detail="Invalid return OTP.")
    returned = db.execute(update(Rental).where(
        Rental.id == rental_id, Rental.status == RentalStatus.RETURN_IN_TRANSIT,
        Rental.delivery_partner_id == current_user.id,
    ).values(status=RentalStatus.RETURNED, returned_date=datetime.now(timezone.utc)))
    if returned.rowcount != 1:
        raise HTTPException(status_code=400, detail="Return was already verified.")
    db.execute(update(Rental).where(Rental.id == rental_id).values(otp_attempts=0, otp_locked_until=None))
    notify_rental(db, rental, RentalStatus.RETURNED)
    db.commit()
    db.refresh(rental)
    return format_rental_response(rental, include_otps=False)


@router.get("/returns/active-run", response_model=List[RentalResponse])
def get_active_return_runs(
    current_user: User = Depends(require_role([UserRole.DELIVERY_PARTNER])),
    db: Session = Depends(get_db),
):
    rentals = db.query(Rental).filter(Rental.status == RentalStatus.RETURN_IN_TRANSIT,
                                      Rental.delivery_partner_id == current_user.id).all()
    return [format_rental_response(r, include_otps=False) for r in rentals]
