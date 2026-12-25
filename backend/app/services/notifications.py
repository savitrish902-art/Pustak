from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.rental import Rental, RentalStatus


READER_MESSAGES = {
    RentalStatus.REQUESTED: "Your rental request was placed.",
    RentalStatus.CONFIRMED: "Your library packed the book for delivery.",
    RentalStatus.OUT_FOR_DELIVERY: "Your book is out for delivery.",
    RentalStatus.ACTIVE: "Your book was delivered and your rental has started.",
    RentalStatus.RETURN_REQUESTED: "Your return was requested.",
    RentalStatus.RETURN_IN_TRANSIT: "Your return is on its way to the library.",
    RentalStatus.RETURNED: "The library received your book for inspection.",
    RentalStatus.COMPLETED: "Your return is complete. Check your rental for the refund amount.",
    RentalStatus.CANCELLED: "Your rental was cancelled. Check your rental for refund status.",
}

OWNER_MESSAGES = {
    RentalStatus.REQUESTED: "A new rental request is ready to pack.",
    RentalStatus.RETURNED: "A returned book is ready for inspection.",
}


def notify_rental(db: Session, rental: Rental, event: RentalStatus) -> None:
    """Add notifications to the same transaction as the successful status change."""
    if event in READER_MESSAGES:
        db.add(Notification(user_id=rental.reader_id, rental_id=rental.id,
                            event=event.value, message=READER_MESSAGES[event]))
    if event in OWNER_MESSAGES:
        db.add(Notification(user_id=rental.library.owner_id, rental_id=rental.id,
                            event=event.value, message=OWNER_MESSAGES[event]))
