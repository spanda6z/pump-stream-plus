"""Customer announcements."""

from html import escape

from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Announcement
from bot.keyboards.customer import announcements_kb, back_to_main_kb

router = Router(name="announcements")


@router.callback_query(F.data == "menu:announcements")
async def announcements_list(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(
        select(Announcement)
        .where(Announcement.is_published.is_(True))
        .order_by(Announcement.published_at.desc(), Announcement.id.desc())
        .limit(20)
    )
    items = list(result.scalars().all())
    if not items:
        await callback.message.edit_text(
            "<b>Announcements</b>\n\nThere are no current announcements.",
            reply_markup=back_to_main_kb(),
            parse_mode="HTML",
        )
    else:
        await callback.message.edit_text(
            "<b>PUMP STREAM — ANNOUNCEMENTS</b>\n\nSelect an announcement:",
            reply_markup=announcements_kb(items),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data.startswith("announcement:"))
async def announcement_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    try:
        announcement_id = int(callback.data.split(":")[1])
    except (IndexError, ValueError):
        await callback.answer("Announcement not found.", show_alert=True)
        return
    item = await session.scalar(
        select(Announcement).where(
            Announcement.id == announcement_id,
            Announcement.is_published.is_(True),
        )
    )
    if item is None:
        await callback.answer("Announcement not found.", show_alert=True)
        return
    published = item.published_at.strftime("%Y-%m-%d %H:%M UTC") if item.published_at else "—"
    text = (
        f"<b>{escape(item.title)}</b>\n"
        f"<i>{published}</i>\n\n"
        f"{escape(item.body)}"
    )
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="« Back to Announcements", callback_data="menu:announcements"))
    builder.row(InlineKeyboardButton(text="« Main Menu", callback_data="menu:main"))
    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()
