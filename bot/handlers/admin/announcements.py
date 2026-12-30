"""Admin announcement publishing."""

from datetime import datetime, timezone
from html import escape

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Announcement
from bot.middlewares.auth import AdminOnlyMiddleware
from bot.states import AdminStates
from bot.keyboards.admin import admin_main_kb

router = Router(name="admin_announcements")
router.message.middleware(AdminOnlyMiddleware())
router.callback_query.middleware(AdminOnlyMiddleware())


async def show_announcements(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(
        select(Announcement).order_by(Announcement.created_at.desc(), Announcement.id.desc())
    )
    items = list(result.scalars().all())
    builder = InlineKeyboardBuilder()
    lines = ["<b>Manage Announcements</b>", ""]
    for item in items[:10]:
        state = "PUBLISHED" if item.is_published else "DRAFT"
        lines.append(f"• {escape(item.title[:70])} — {state}")
        builder.row(
            InlineKeyboardButton(
                text=f"{'✓' if item.is_published else '○'} {item.title[:42]}",
                callback_data=f"announcement_toggle:{item.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="+ New Announcement", callback_data="admin:add_announcement"))
    builder.row(InlineKeyboardButton(text="« Admin Panel", callback_data="admin:main"))
    await callback.message.edit_text(
        "\n".join(lines) if items else "<b>Manage Announcements</b>\n\nNo announcements yet.",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin:announcements")
async def manage_announcements(callback: CallbackQuery, session: AsyncSession) -> None:
    await show_announcements(callback, session)
    await callback.answer()


@router.callback_query(F.data.startswith("announcement_toggle:"))
async def toggle_announcement(callback: CallbackQuery, session: AsyncSession) -> None:
    try:
        item_id = int(callback.data.split(":")[1])
    except (IndexError, ValueError):
        await callback.answer("Announcement not found.", show_alert=True)
        return
    item = await session.get(Announcement, item_id)
    if item is None:
        await callback.answer("Announcement not found.", show_alert=True)
        return
    item.is_published = not item.is_published
    item.published_at = datetime.now(timezone.utc) if item.is_published else None
    await session.commit()
    await callback.answer("Announcement published." if item.is_published else "Announcement unpublished.")
    await show_announcements(callback, session)


@router.callback_query(F.data == "admin:add_announcement")
async def add_announcement_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.adding_announcement_title)
    await callback.message.edit_text("Send the announcement title (max 255 characters):")
    await callback.answer()


@router.message(AdminStates.adding_announcement_title)
async def add_announcement_title(message: Message, state: FSMContext) -> None:
    title = (message.text or "").strip()
    if len(title) < 3 or len(title) > 255 or len(escape(title)) > 800:
        await message.answer("Title must be 3–255 characters and safe to display in Telegram.")
        return
    await state.update_data(announcement_title=title)
    await state.set_state(AdminStates.adding_announcement_body)
    await message.answer("Send the announcement body (max 3500 characters):")


@router.message(AdminStates.adding_announcement_body)
async def add_announcement_body(message: Message, session: AsyncSession, state: FSMContext) -> None:
    body = (message.text or "").strip()
    if not body or len(escape(body)) > 2500:
        await message.answer("Announcement body is too long after formatting (maximum 2,500 rendered characters).")
        return
    data = await state.get_data()
    item = Announcement(
        title=data["announcement_title"],
        body=body,
        is_published=False,
        created_by=message.from_user.id,
    )
    session.add(item)
    await session.commit()
    await state.clear()
    await message.answer(
        f"Announcement <b>{escape(item.title)}</b> saved as a draft. "
        "Publish it from Admin → Manage Announcements.",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
