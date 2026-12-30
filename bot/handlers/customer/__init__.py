from aiogram import Router

from .start import router as start_router
from .order import router as order_router
from .my_orders import router as my_orders_router
from .support import router as support_router
from .faq import router as faq_router
from .documents import router as documents_router

router = Router(name="customer")
router.include_router(start_router)
router.include_router(order_router)
router.include_router(my_orders_router)
router.include_router(support_router)
router.include_router(faq_router)
router.include_router(documents_router)
