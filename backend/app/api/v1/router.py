from fastapi import APIRouter
from app.api.v1.endpoints import auth, libraries, books, inventory, rentals, deliveries, notifications, payments
from app.api.v1.endpoints import saved_books

api_router = APIRouter()

# Authentication endpoints under /api/v1/auth
api_router.include_router(auth.router)

# Library management endpoints under /api/v1/libraries
api_router.include_router(libraries.router)

# Books master catalog endpoints under /api/v1/books
api_router.include_router(books.router)

# Library inventory endpoints under /api/v1/inventory
api_router.include_router(inventory.router)

# Rental orders & checkout endpoints under /api/v1/rentals
api_router.include_router(rentals.router)

# Delivery partner dispatches & OTP endpoints under /api/v1/deliveries
api_router.include_router(deliveries.router)
api_router.include_router(notifications.router)
api_router.include_router(payments.router)
api_router.include_router(saved_books.router)
