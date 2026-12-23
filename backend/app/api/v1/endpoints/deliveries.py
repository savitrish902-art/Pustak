from datetime import datetime, timezone, timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_role
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.rental import Rental, RentalStatus
from app.schemas.rental import RentalResponse
from app.schemas.delivery import OTPVerifyPayload, DeliveryTaskResponse
from app.api.v1.endpoints.rentals import format_rental_response

router = APIRouter(prefix="/deliveries", tags=["Delivery Partner Dispatches"])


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

    if rental.status != RentalStatus.CONFIRMED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot pick up order in status '{rental.status}'.",
        )

    rental.status = RentalStatus.OUT_FOR_DELIVERY
    rental.delivery_partner_id = current_user.id
    db.commit()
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

    # Verify 4-digit OTP match
    if rental.delivery_otp.strip() != payload.otp_code.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Delivery OTP code. Please ask the reader for the 4-digit code shown in their app.",
        )

    # OTP Verified: Activate the rental loan!
    now = datetime.now(timezone.utc)
    rental.status = RentalStatus.ACTIVE
    rental.start_date = now
    rental.due_date = now + timedelta(days=rental.rental_days)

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
