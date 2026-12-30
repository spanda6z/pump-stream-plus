"""Admin welcome banner management."""

from html import escape

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Banner
from bot.middlewares.auth import AdminOnlyMiddleware
from bot.states import AdminStates

router = Router(name="admin_banners")
router.message.middleware(AdminOnlyMiddleware())
router.callback_query.middleware(AdminOnlyMiddleware())


@router.callback_query(F.data == "admin:banners")
async def manage_banners(callback: CallbackQuery, session: AsyncSession) -> None:
    result = await session.execute(select(Banner).order_by(Banner.created_at.desc()).limit(10))
    banners = list(result.scalars().all())
    builder = InlineKeyboardBuilder()
    lines = ["<b>Welcome Banners</b>", ""]
    for banner in banners:
        state = "ACTIVE" if banner.is_active else "INACTIVE"
        lines.append(f"• {escape(banner.title[:70])} — {state}")
        builder.row(
            InlineKeyboardButton(
                text=f"{'✓' if banner.is_active else '○'} {banner.title[:35]}",
                callback_data=f"banner_toggle:{banner.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="Upload New Banner", callback_data="admin:upload_banner"))
    builder.row(InlineKeyboardButton(text="« Admin Panel", callback_data="admin:main"))
    await callback.message.edit_text(
        "\n".join(lines) if banners else "<b>Welcome Banners</b>\n\nNo banners uploaded.",
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("banner_toggle:"))
async def toggle_banner(callback: CallbackQuery, session: AsyncSession) -> None:
    banner_id = int(callback.data.split(":")[1])
    banner = await session.get(Banner, banner_id)
    if banner is None:
        await callback.answer("Banner not found.", show_alert=True)
        return
    if banner.is_active:
        banner.is_active = False
    else:
        await session.execute(
            select(Banner).where(Banner.is_active.is_(True)).with_for_update()
        )
        active = list((await session.execute(
            select(Banner).where(Banner.is_active.is_(True))
        )).scalars().all())
        for item in active:
            item.is_active = False
        banner.is_active = True
    await session.commit()
    await callback.answer("Banner updated.")
    await manage_banners(callback, session)


@router.callback_query(F.data == "admin:upload_banner")
async def upload_banner_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(AdminStates.uploading_banner)
    await callback.message.edit_text(
        "Send the welcome banner image with an optional caption. "
        "Uploading it will make it the active customer welcome banner."
    )
    await callback.answer()


@router.message(AdminStates.uploading_banner)
async def upload_banner(message: Message, session: AsyncSession, state: FSMContext) -> None:
    if not message.photo:
        await message.answer("Please send an image as a Telegram photo.")
        return
    caption = (message.caption or "").strip()
    if len(escape(caption)) > 900:
        await message.answer("Banner caption is too long for Telegram.")
        return

    active = list((await session.execute(
        select(Banner).where(Banner.is_active.is_(True))
    )).scalars().all())
    for item in active:
        item.is_active = False

    title = caption.splitlines()[0][:255] if caption else "Pump Stream Welcome Banner"
    session.add(
        Banner(
            title=title,
            caption=caption or None,
            file_id=message.photo[-1].file_id,
            is_active=True,
            created_by=message.from_user.id,
        )
    )
    await session.commit()
    await state.clear()
    await message.answer(
        f"Welcome banner <b>{escape(title)}</b> uploaded and activated.",
        parse_mode="HTML",
    )
