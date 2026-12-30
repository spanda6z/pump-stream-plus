from aiogram import Router

from .customer import router as customer_router
from .admin import router as admin_router


def setup_routers() -> Router:
    root = Router()
    root.include_router(customer_router)
    root.include_router(admin_router)
    return root
