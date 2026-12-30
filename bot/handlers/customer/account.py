"""Customer account overview."""

from html import escape

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import User, Order
from bot.keyboards.customer import back_to_main_kb

router = Router(name="account")


@router.callback_query(F.data == "menu:account")
async def account_overview(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await session.scalar(
        select(User).where(User.telegram_id == callback.from_user.id)
    )
    if user is None:
        await callback.message.edit_text(
            "Open /start first to create your Pump Stream account.",
            reply_markup=back_to_main_kb(),
        )
        await callback.answer()
        return

    total_orders = await session.scalar(
        select(func.count(Order.id)).where(Order.user_id == user.id)
    ) or 0
    username = f"@{escape(user.username)}" if user.username else "Not set"
    name = escape((" ".join(part for part in (user.first_name, user.last_name) if part) or "Telegram customer")[:80])
    joined = user.created_at.strftime("%Y-%m-%d") if user.created_at else "—"

    text = (
        "<b>PUMP STREAM — MY ACCOUNT</b>\n\n"
        f"<b>Profile:</b> {name}\n"
        f"<b>Telegram:</b> {username}\n"
        f"<b>Telegram ID:</b> <code>{user.telegram_id}</code>\n"
        f"<b>Orders placed:</b> {total_orders}\n"
        f"<b>Member since:</b> {joined}\n\n"
        "Your account is linked to your Telegram identity. "
        "For project-profile changes or account assistance, contact Admin Support."
    )
    await callback.message.edit_text(text, reply_markup=back_to_main_kb(), parse_mode="HTML")
    await callback.answer()
