from aiogram import Router

from .panel import router as panel_router
from .orders import router as orders_router
from .settings import router as settings_router
from .broadcast import router as broadcast_router
from .announcements import router as announcements_router
from .banners import router as banners_router

router = Router(name="admin")
router.include_router(panel_router)
router.include_router(orders_router)
router.include_router(settings_router)
router.include_router(broadcast_router)
router.include_router(announcements_router)
router.include_router(banners_router)
