""" /start and main menu """

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from html import escape

from bot.keyboards.customer import main_menu_kb
from bot.services.order_service import OrderService
from bot.db.models import Banner

router = Router(name="start")


WELCOME = (
    "🚀 <b>WELCOME TO PUMP STREAM</b>\n\n"
    "Your Professional Promotional Platform for the "
    "<b>Pump.fun</b> Ecosystem.\n\n"
    "We provide promotional services designed to help projects "
    "gain visibility and exposure through:\n\n"
    "🎬 <b>Takes Video Promotion</b> — Animated videos and promotional posts.\n"
    "📢 <b>Pump.fun Callouts</b> — Dedicated token promotion packages.\n"
    "🔴 <b>Pump.fun Livestream</b> — Flexible livestream promotional packages.\n\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "<b>PROMOTION. VISIBILITY. EXPOSURE.</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n\n"
    "Choose an option below to get started:"
)


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession, state: FSMContext) -> None:
    await state.clear()
    svc = OrderService(session)
    await svc.get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
    )
    banner = await session.scalar(
        select(Banner)
        .where(Banner.is_active.is_(True))
        .order_by(Banner.created_at.desc())
        .limit(1)
    )
    if banner is not None:
        await message.answer_photo(
            banner.file_id,
            caption=escape(banner.caption or "PUMP STREAM — PROMOTION. VISIBILITY. EXPOSURE."),
        )
    await message.answer(WELCOME, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(WELCOME, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.callback_query(F.data == "menu:main")
async def cb_main_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(WELCOME, reply_markup=main_menu_kb(), parse_mode="HTML")
    await callback.answer()
