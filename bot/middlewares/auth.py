"""Restrict handlers to authorised admin Telegram IDs."""

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import get_settings
from bot.db.models import Admin


class AdminOnlyMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = None
        if isinstance(event, Message):
            user = event.from_user
        elif isinstance(event, CallbackQuery):
            user = event.from_user

        if not user:
            return None

        settings = get_settings()
        allowed = set(settings.admin_id_list)

        # also check DB admins table
        session: AsyncSession = data.get("session")
        if session:
            result = await session.execute(
                select(Admin.telegram_id).where(Admin.is_active.is_(True))
            )
            for (tid,) in result.all():
                allowed.add(tid)

        if user.id not in allowed:
            if isinstance(event, CallbackQuery):
                await event.answer("Access denied.", show_alert=True)
            elif isinstance(event, Message):
                await event.answer("Access denied. This command is restricted to administrators.")
            return None

        return await handler(event, data)
