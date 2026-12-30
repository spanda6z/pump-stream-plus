""" /start and main menu """

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.customer import main_menu_kb
from bot.services.order_service import OrderService

router = Router(name="start")


WELCOME = (
    "🚀 <b>WELCOME TO PUMP STREAM</b>\n\n"
    "Your promotional media platform for the <b>Pump.fun</b> ecosystem.\n\n"
    "Explore our services and choose a package for your project:\n\n"
    "🎬 <b>Takes Video Promotion</b>\n"
    "Animated video content with scheduled promotional posts.\n\n"
    "📢 <b>Pump.fun Callouts</b>\n"
    "Choose from callout packages with different quantities.\n\n"
    "🔴 <b>Pump.fun Livestream</b>\n"
    "Select a livestream package by duration.\n\n"
    "<b>PROMOTION. VISIBILITY. EXPOSURE.</b>\n\n"
    "Browse services, review package details, place an order, "
    "and follow your order updates directly in Telegram."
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
